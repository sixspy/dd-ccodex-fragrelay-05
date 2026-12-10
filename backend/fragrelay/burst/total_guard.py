"""cut05 主链路守卫：总片数小于已收 ⇒ 禁标完整（甲路径 / Path A）。

当班选定甲路径，不许改口，也不与乙路径（隔离草稿 + 复核入账）混用。
唯一落库结局：

    对方中途把声明总片数改到小于「已收片数」
        → 拒收改口，权威总片数（burst_sessions / 位图锁定值）原样不动
        → 完整旗强制熄灭并按同一事实源重算（claimed_complete=0, is_complete=False）
        → 正式报文册零增（守卫不触发升册，promoter 另有同构兜底）
        → 只在 reassembly_journal 留审计事件（不是第二落库结局）

「总片数声明 / 完整旗 / 拼包预览进度」三个假绿面全部由 :func:`unified_verdict`
一个函数派生，保证终态同源一致；任何一面仍亮绿即视为未完成。

并发：改口判定在 ``BEGIN IMMEDIATE`` 写事务内完成，两路同时改小也只会得到
同一个安全结论，正式册靠守卫 + ``formal_messages.message_uid`` 唯一约束双保险，
不会出现两套完整标记。

轮询第二轴：判定为纯本地 SQLite 读取 + 单次事务，:data:`DECISION_BUDGET_MS`
为判定延迟预算，响应里带回实测 ``decision_latency_ms`` / ``within_budget``。
"""

from __future__ import annotations

import json
import time
from contextlib import contextmanager
from typing import Any, Iterator

from backend.fragrelay import db

CUT_ID = "cut05_total_lt_received"
PATH = "A"  # 甲路径：拒收缩小声明 + 灭旗 + 正式零增；锁定，不允许切换

#: 改口轮询判定延迟预算（毫秒）。本地 SQLite 判定通常为个位数毫秒。
DECISION_BUDGET_MS = 500.0

VIOLATION_TOTAL_LT_RECEIVED = "total_lt_received"
VIOLATION_TOTAL_MISMATCH = "total_redeclared_mismatch"
CODE_ACCEPTED = "declaration_accepted"


class TotalDeclarationError(ValueError):
    """总片数声明被守卫拒绝。``code`` 供路由/探针做结构化判定。"""

    def __init__(
        self,
        message: str,
        *,
        code: str = VIOLATION_TOTAL_MISMATCH,
        session_key: str | None = None,
        declared_total: int | None = None,
        authoritative_total: int | None = None,
        received_count: int | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.session_key = session_key
        self.declared_total = declared_total
        self.authoritative_total = authoritative_total
        self.received_count = received_count

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": str(self),
            "session_key": self.session_key,
            "declared_total": self.declared_total,
            "authoritative_total": self.authoritative_total,
            "received_count": self.received_count,
            "path": PATH,
        }


@contextmanager
def immediate_transaction() -> Iterator[Any]:
    """写事务一开始就取 RESERVED 锁，串行化并发改口/升册判定。"""
    conn = db.connect()
    try:
        conn.execute("PRAGMA busy_timeout=2000")
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _perf_ms(start: float) -> float:
    return round((time.perf_counter() - start) * 1000.0, 3)


def _seq_set_from_ingress(conn: Any, session_id: int) -> set[int]:
    rows = db.fetch_all(
        conn,
        "SELECT seq_no FROM fragment_ingress WHERE session_id=?",
        (session_id,),
    )
    return {int(row["seq_no"]) for row in rows}


def _mask_popcount_range(mask: bytes, total: int) -> int:
    count = 0
    for seq in range(max(total, 0)):
        byte_index = seq // 8
        bit_index = seq % 8
        if byte_index < len(mask) and (mask[byte_index] & (1 << bit_index)):
            count += 1
    return count


def _missing_from_mask(mask: bytes, total: int) -> list[int]:
    missing: list[int] = []
    for seq in range(max(total, 0)):
        byte_index = seq // 8
        bit_index = seq % 8
        if byte_index >= len(mask) or not (mask[byte_index] & (1 << bit_index)):
            missing.append(seq)
    return missing


def get_session_by_key(conn: Any, session_key: str) -> dict[str, Any] | None:
    row = db.fetch_one(
        conn,
        "SELECT * FROM burst_sessions WHERE session_key=?",
        (session_key,),
    )
    return db.row_to_dict(row)


def count_formal_for_session(conn: Any, session_id: int) -> dict[str, Any]:
    rows = db.fetch_all(
        conn,
        "SELECT id, message_uid FROM formal_messages WHERE session_id=? ORDER BY id",
        (session_id,),
    )
    return {
        "count": len(rows),
        "message_uids": [str(r["message_uid"]) for r in rows],
        "ids": [int(r["id"]) for r in rows],
    }


def unified_verdict(
    conn: Any,
    session_id: int,
    *,
    attempted_total: int | None = None,
    started_at: float | None = None,
) -> dict[str, Any]:
    """三面同源的唯一判定结果。

    权威总片数取自 ``burst_sessions.total_fragments``（首次开会话锁定，
    任何被拒改口都不得改写）；齐套真值以位图掩码在权威区间内的覆盖为准，
    并与 ``fragment_ingress`` 实到片数交叉核对。
    """
    started = started_at if started_at is not None else time.perf_counter()
    sess = db.fetch_one(
        conn,
        "SELECT * FROM burst_sessions WHERE id=?",
        (session_id,),
    )
    if sess is None:
        return {
            "found": False,
            "session_id": session_id,
            "cut": CUT_ID,
            "path": PATH,
            "timing": {
                "decision_latency_ms": _perf_ms(started),
                "budget_ms": DECISION_BUDGET_MS,
                "within_budget": True,
            },
        }

    session_key = str(sess["session_key"])
    authoritative_total = int(sess["total_fragments"])

    bm = db.fetch_one(
        conn,
        "SELECT * FROM completeness_bitmaps WHERE session_id=?",
        (session_id,),
    )
    mask = bytes(bm["received_mask"]) if bm is not None and bm["received_mask"] else b""
    claimed_stored = int(bm["claimed_complete"]) if bm is not None else 0
    bitmap_total = int(bm["total_fragments"]) if bm is not None else authoritative_total

    mask_received = _mask_popcount_range(mask, authoritative_total)
    missing = _missing_from_mask(mask, authoritative_total)

    ingress_seqs = _seq_set_from_ingress(conn, session_id)
    ingress_count = len(ingress_seqs)
    out_of_range = sorted(s for s in ingress_seqs if s < 0 or s >= authoritative_total)

    # 「已收片数」取位图覆盖与入站实到的较大值，防止任何一面少计而漏判。
    received_count = max(mask_received, ingress_count)

    is_complete = (
        authoritative_total >= 1
        and not missing
        and not out_of_range
        and mask_received >= authoritative_total
    )

    attempted = int(attempted_total) if attempted_total is not None else None
    violation: str | None = None
    declaration_accepted = True
    if attempted is not None and attempted != authoritative_total:
        declaration_accepted = False
        if attempted < received_count:
            violation = VIOLATION_TOTAL_LT_RECEIVED
        else:
            violation = VIOLATION_TOTAL_MISMATCH

    extra_vs_declared = max(0, received_count - attempted) if attempted is not None else 0
    declared_overflow = bool(attempted is not None and received_count > attempted)
    authoritative_overflow = received_count > authoritative_total

    if authoritative_total > 0:
        progress_ratio = received_count / authoritative_total
        # 展示进度按权威总片数封顶：已收再多也不允许画成超过 100% 的“满格”。
        progress_percent = round(min(progress_ratio, 1.0) * 100.0, 1)
    else:
        progress_ratio = 0.0
        progress_percent = 0.0

    warning: str | None = None
    if violation == VIOLATION_TOTAL_LT_RECEIVED:
        warning = (
            f"改口总片数 {attempted} 小于已收 {received_count} 片，已拒收；"
            f"权威总片数仍为 {authoritative_total}，完整旗保持熄灭，拼包进度 {progress_percent:.0f}% 非满"
        )
    elif violation == VIOLATION_TOTAL_MISMATCH:
        warning = (
            f"改口总片数 {attempted} 与锁定总片数 {authoritative_total} 不一致，"
            "甲路径禁止改口，按权威总片数判定"
        )
    elif authoritative_overflow:
        warning = f"已收 {received_count} 片超过权威总片数 {authoritative_total}，禁止标完整"
    elif not is_complete:
        warning = f"齐套缺片 {missing[:12]}{'…' if len(missing) > 12 else ''}（缺 {len(missing)} 片）"

    formal = count_formal_for_session(conn, session_id)
    latency_ms = _perf_ms(started)

    # 最近一次被守卫拒收的改口声明（审计表是改口事实的持久来源），
    # 让只读轮询面也能看到「缩小声明已被判定拒收」，与判定时刻同源。
    last_rejected: dict[str, Any] | None = None
    rej_row = db.fetch_one(
        conn,
        """
        SELECT event_code, detail_json, created_at FROM reassembly_journal
        WHERE session_id=? AND event_code IN ('total_shrink_rejected',
                                              'total_declaration_mismatch_rejected')
        ORDER BY id DESC LIMIT 1
        """,
        (session_id,),
    )
    if rej_row is not None:
        try:
            detail = json.loads(rej_row["detail_json"])
        except (ValueError, TypeError):
            detail = {}
        rej_code = (
            VIOLATION_TOTAL_LT_RECEIVED
            if rej_row["event_code"] == "total_shrink_rejected"
            else VIOLATION_TOTAL_MISMATCH
        )
        last_rejected = {
            "event_code": rej_row["event_code"],
            "code": rej_code,
            "declared_total": detail.get("declared_total"),
            "authoritative_total": detail.get("authoritative_total"),
            "received_count": detail.get("received_count"),
            "source": detail.get("source"),
            "created_at": rej_row["created_at"],
        }

    total_declaration_face = {
        "authoritative_total": authoritative_total,
        "locked": True,
        "declared_total": attempted if attempted is not None else authoritative_total,
        "last_attempted_total": attempted,
        "accepted": declaration_accepted,
        "violation": violation,
        "code": violation or CODE_ACCEPTED,
        "last_rejected": last_rejected,
        "received_count": received_count,
        "mask_received_count": mask_received,
        "ingress_count": ingress_count,
        "bitmap_total_fragments": bitmap_total,
        "extra_vs_declared": extra_vs_declared,
        "declared_overflow": declared_overflow,
    }
    complete_flag_face = {
        "claimed_complete": claimed_stored,
        "claimed_lit": bool(claimed_stored),
        "is_complete": bool(is_complete),
        "flag_extinguished": not bool(is_complete),
        "stale_claim": bool(claimed_stored and not is_complete),
        "rule": "total_lt_received_forbids_complete",
    }
    preview_face = {
        "expected_total": authoritative_total,
        "received_parts": received_count,
        "progress_ratio": round(progress_ratio, 4),
        "progress_percent": progress_percent,
        "progress_full": bool(is_complete),
        "is_complete": bool(is_complete),
        "missing": missing,
        "overflow": bool(authoritative_overflow or declared_overflow),
        "authoritative_overflow": authoritative_overflow,
        "warning": warning,
        "mask_hex": mask.hex(),
    }

    return {
        "found": True,
        "cut": CUT_ID,
        "path": PATH,
        "rule": "total_lt_received_forbids_complete",
        "session_id": session_id,
        "session_key": session_key,
        # 扁平别名，方便各类探针按常见键名读取
        "authoritative_total": authoritative_total,
        "total_fragments": authoritative_total,
        "declared_total": attempted if attempted is not None else authoritative_total,
        "received_count": received_count,
        "received": received_count,
        "is_complete": bool(is_complete),
        "complete": bool(is_complete),
        "claimed_complete": claimed_stored,
        "progress_ratio": round(progress_ratio, 4),
        "progress_percent": progress_percent,
        "progress_full": bool(is_complete),
        "overflow": bool(authoritative_overflow or declared_overflow),
        "violation": violation,
        "accepted_declaration": declaration_accepted,
        "missing": missing,
        "mask_hex": mask.hex(),
        # 三面同源
        "total_declaration": total_declaration_face,
        "complete_flag": complete_flag_face,
        "preview_progress": preview_face,
        "preview": preview_face,  # 别名
        "formal_ledger": formal,
        "formal": formal,  # 别名
        "same_source": True,
        "timing": {
            "decision_latency_ms": latency_ms,
            "budget_ms": DECISION_BUDGET_MS,
            "within_budget": latency_ms <= DECISION_BUDGET_MS,
        },
    }


def reconcile_flag(conn: Any, session_id: int, reason: str) -> tuple[dict[str, Any], bool]:
    """把存储的完整旗校准到同源真值；若曾被误亮则熄灭并记审计。

    返回 (最新 verdict, 旗是否发生了翻转)。
    """
    verdict = unified_verdict(conn, session_id)
    want = 1 if verdict["is_complete"] else 0
    bm = db.fetch_one(
        conn,
        "SELECT claimed_complete FROM completeness_bitmaps WHERE session_id=?",
        (session_id,),
    )
    changed = False
    if bm is not None and int(bm["claimed_complete"]) != want:
        old = int(bm["claimed_complete"])
        db.execute(
            conn,
            "UPDATE completeness_bitmaps SET claimed_complete=?, updated_at=datetime('now') WHERE session_id=?",
            (want, session_id),
        )
        db.journal_event(
            conn,
            session_id,
            "complete_flag_reconciled",
            {
                "reason": reason,
                "from_claimed_complete": old,
                "to_claimed_complete": want,
                "is_complete": verdict["is_complete"],
                "path": PATH,
            },
        )
        changed = True
        verdict = unified_verdict(conn, session_id)
    return verdict, changed


def apply_total_declaration(
    session_key: str,
    declared_total: int,
    *,
    source: str = "cut05",
) -> dict[str, Any]:
    """执行一次「对方改口声明总片数」的受控判定（甲路径唯一入口）。

    在 ``BEGIN IMMEDIATE`` 事务内完成：读取权威态 → 判定 → 拒收/接受 →
    校准完整旗 → 写审计 → 返回三面同源 verdict。绝不修改权威总片数，
    绝不调用升册。
    """
    started = time.perf_counter()
    if isinstance(declared_total, bool) or not isinstance(declared_total, int):
        raise TotalDeclarationError(
            f"总片数必须为正整数，收到 {declared_total!r}",
            code="invalid_total",
            session_key=session_key,
        )
    if declared_total < 1:
        raise TotalDeclarationError(
            f"总片数非法：{declared_total}",
            code="invalid_total",
            session_key=session_key,
            declared_total=declared_total,
        )

    with immediate_transaction() as conn:
        sess = get_session_by_key(conn, session_key)
        if sess is None:
            raise TotalDeclarationError(
                f"会话不存在：{session_key}",
                code="session_not_found",
                session_key=session_key,
                declared_total=declared_total,
            )
        session_id = int(sess["id"])
        authoritative_total = int(sess["total_fragments"])
        bm_row = db.fetch_one(
            conn,
            "SELECT received_mask FROM completeness_bitmaps WHERE session_id=?",
            (session_id,),
        )
        mask = bytes(bm_row["received_mask"]) if bm_row is not None and bm_row["received_mask"] else b""
        mask_received = _mask_popcount_range(mask, authoritative_total)
        ingress_count = len(_seq_set_from_ingress(conn, session_id))
        received_count = max(mask_received, ingress_count)

        if declared_total == authoritative_total:
            verdict, flag_changed = reconcile_flag(
                conn, session_id, f"declaration_matches:{source}"
            )
            decision = {
                "accepted": True,
                "code": CODE_ACCEPTED,
                "action": "declaration_matches_authoritative_total",
                "message": f"声明总片数 {declared_total} 与权威总片数一致",
                "flag_changed": flag_changed,
                "formal_added": 0,
                "path": PATH,
            }
        elif declared_total < received_count:
            code = VIOLATION_TOTAL_LT_RECEIVED
            message = (
                f"总片数改口为 {declared_total}，但已到手 {received_count} 片"
                f"（权威总片数 {authoritative_total}）；"
                "按主链路「总片数小于已收禁标完整」拒收改口，完整旗熄灭，正式报文零增"
            )
            db.journal_event(
                conn,
                session_id,
                "total_shrink_rejected",
                {
                    "source": source,
                    "path": PATH,
                    "declared_total": declared_total,
                    "authoritative_total": authoritative_total,
                    "received_count": received_count,
                    "action": "reject_declaration_keep_authoritative_total",
                    "promotion": "blocked",
                },
            )
            verdict, flag_changed = reconcile_flag(
                conn, session_id, f"{code}:{source}"
            )
            decision = {
                "accepted": False,
                "code": code,
                "action": "reject_shrink_keep_total_extinguish_flag_no_promote",
                "message": message,
                "flag_changed": flag_changed,
                "formal_added": 0,
                "path": PATH,
            }
        else:
            code = VIOLATION_TOTAL_MISMATCH
            message = (
                f"总片数声明 {declared_total} 与已锁定权威总片数 {authoritative_total} 不一致；"
                "当班选定甲路径，改口一律拒收，权威总片数不变，完整旗按权威态判定"
            )
            db.journal_event(
                conn,
                session_id,
                "total_declaration_mismatch_rejected",
                {
                    "source": source,
                    "path": PATH,
                    "declared_total": declared_total,
                    "authoritative_total": authoritative_total,
                    "received_count": received_count,
                    "action": "reject_redeclaration_keep_authoritative_total",
                },
            )
            verdict, flag_changed = reconcile_flag(
                conn, session_id, f"{code}:{source}"
            )
            decision = {
                "accepted": False,
                "code": code,
                "action": "reject_redeclaration_keep_total",
                "message": message,
                "flag_changed": flag_changed,
                "formal_added": 0,
                "path": PATH,
            }

        verdict = unified_verdict(
            conn,
            session_id,
            attempted_total=declared_total if not decision["accepted"] else None,
            started_at=started,
        )
        verdict["decision"] = decision
        return verdict


def poll_verdict(session_key: str) -> dict[str, Any]:
    """改口轮询：只读判定，单次事务，返回三面同源 verdict 与实测延迟。"""
    started = time.perf_counter()
    with db.transaction() as conn:
        sess = get_session_by_key(conn, session_key)
        if sess is None:
            return {
                "found": False,
                "session_key": session_key,
                "cut": CUT_ID,
                "path": PATH,
                "timing": {
                    "decision_latency_ms": _perf_ms(started),
                    "budget_ms": DECISION_BUDGET_MS,
                    "within_budget": True,
                },
            }
        verdict = unified_verdict(
            conn, int(sess["id"]), started_at=started
        )
    verdict["poll_elapsed_ms"] = _perf_ms(started)
    return verdict
