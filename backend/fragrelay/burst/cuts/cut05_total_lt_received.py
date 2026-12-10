"""Cut 05 — 总片数小于已收（fragrelay-05）。

当班选定 **甲路径（Path A）** 并锁定，不与乙路径（隔离草稿 + 复核入账）混用：

* 先按较大总片数 ``big_total`` 收下 ``received`` 片（改口前完整旗为灭）；
* 对方把声明总片数改口为 ``shrunk_total < received``；
* 守卫 :mod:`backend.fragrelay.burst.total_guard` 拒收改口、权威总片数不变、
  完整旗熄灭（``claimed_complete=0 / is_complete=False``）、正式报文册零增；
* 总片数声明 / 完整旗 / 拼包预览进度三面全部取自同一个 ``unified_verdict``；
* 并发改口在 ``BEGIN IMMEDIATE`` 下串行判定，正式册不会出现两套完整标记；
* 判定同步完成并回报延迟，满足改口轮询预算第二轴。

``handle(payload)`` 同时被 ``POST /api/cuts/cut05`` 挂载；额外提供
``GET /api/cuts/cut05/verdict/{session_key}`` 轮询与
``POST /api/cuts/cut05/contend`` 争用演练。
"""

from __future__ import annotations

import base64
import hashlib
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from fastapi import APIRouter

from backend.fragrelay import db
from backend.fragrelay.burst import total_guard

router = APIRouter()

CUT_ID = total_guard.CUT_ID
TASK_ID = "fragrelay-05"
TITLE = "总片数小于已收禁标完整"
PATH = total_guard.PATH

DEFAULT_BIG_TOTAL = 8
DEFAULT_RECEIVED = 6
DEFAULT_SHRUNK_TOTAL = 3
DEFAULT_GATEWAY_CODE = "GW-NORTH-01"
DEFAULT_VERSION_TAG = "mesh-burst-v3"


# --------------------------------------------------------------------------- #
# 小工具
# --------------------------------------------------------------------------- #
def _pick(payload: dict[str, Any], keys: tuple[str, ...], default: Any = None) -> Any:
    for key in keys:
        if key in payload and payload[key] is not None:
            return payload[key]
    return default


def _as_int(value: Any, name: str, default: int) -> int:
    if value is None:
        return default
    if isinstance(value, bool):
        raise ValueError(f"{name} 必须是整数")
    return int(value)


def _checksum(seq_no: int, raw: bytes) -> str:
    digest = hashlib.sha256()
    digest.update(str(seq_no).encode("utf-8"))
    digest.update(raw)
    return digest.hexdigest()


def _ensure_bootstrap() -> None:
    """直调 handle（无 HTTP startup）时也保证网关/版本/种子就绪；幂等。"""
    from backend.fragrelay.seed import bootstrap_database

    bootstrap_database()


def _feed_fragment(
    session_key: str,
    seq_no: int,
    total: int,
    text: str,
    gateway_code: str = DEFAULT_GATEWAY_CODE,
    version_tag: str = DEFAULT_VERSION_TAG,
) -> dict[str, Any]:
    """走主写路径投喂一片（含校验和、位图、预览、升册判定全链路）。"""
    from backend.fragrelay.burst import fragment

    raw = text.encode("utf-8")
    body = {
        "session_key": session_key,
        "seq_no": seq_no,
        "total": total,
        "payload_b64": base64.b64encode(raw).decode("ascii"),
        "checksum_hex": _checksum(seq_no, raw),
        "gateway_code": gateway_code,
        "version_tag": version_tag,
    }
    return fragment.burst_feed_from_json(body)


def _compact_face(verdict: dict[str, Any]) -> dict[str, Any]:
    return {
        "session_key": verdict.get("session_key"),
        "authoritative_total": verdict.get("authoritative_total"),
        "declared_total": verdict.get("declared_total"),
        "received_count": verdict.get("received_count"),
        "is_complete": verdict.get("is_complete"),
        "claimed_complete": verdict.get("claimed_complete"),
        "progress_percent": verdict.get("progress_percent"),
        "progress_full": verdict.get("progress_full"),
        "violation": verdict.get("violation"),
        "accepted_declaration": verdict.get("accepted_declaration"),
        "formal_count": verdict.get("formal_ledger", {}).get("count", 0),
    }


def _validate_chain(big: int, received_n: int, small: int) -> None:
    if big < 1 or small < 1:
        raise ValueError("总片数必须为正整数")
    if received_n < 1:
        raise ValueError("复现要求至少收下 1 片")
    if not (small < received_n < big):
        raise ValueError(
            f"复现链要求 shrunk_total({small}) < received({received_n}) < big_total({big})，"
            "否则不满足「改口前完整旗灭、改口后已收多于新总片数」的条件"
        )


# --------------------------------------------------------------------------- #
# 场景：标准复现（先大总片数收若干 → 改口缩小 → 守卫处置 → 三面同源终态）
# --------------------------------------------------------------------------- #
def _setup_burst(
    session_key: str,
    big_total: int,
    received_n: int,
    payload: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    payload = payload or {}
    gateway = str(_pick(payload, ("gateway_code", "gateway"), DEFAULT_GATEWAY_CODE))
    version = str(_pick(payload, ("version_tag", "version"), DEFAULT_VERSION_TAG))
    chunks = payload.get("chunks")
    steps: list[dict[str, Any]] = []
    for seq in range(received_n):
        if isinstance(chunks, list) and seq < len(chunks):
            text = str(chunks[seq])
        else:
            text = f"cut05 演练片 seq={seq}（大总片数 {big_total} 下的第 {seq + 1} 片）"
        result = _feed_fragment(session_key, seq, big_total, text, gateway, version)
        steps.append(
            {
                "seq_no": seq,
                "total_declared": big_total,
                "status": result.get("status"),
                "bitmap_is_complete": bool(result.get("bitmap", {}).get("is_complete")),
                "promoted": bool(result.get("promoted")),
            }
        )
    return steps


def run_reproduce(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = payload or {}
    started = time.perf_counter()
    _ensure_bootstrap()

    session_key = _pick(payload, ("session_key", "key", "session"), None)
    if not session_key:
        session_key = f"CUT05-REPRO-{uuid.uuid4().hex[:10]}"
    big_total = _as_int(
        _pick(payload, ("big_total", "large_total", "total_before", "total_big", "original_total")),
        "big_total",
        DEFAULT_BIG_TOTAL,
    )
    received_n = _as_int(
        _pick(payload, ("received", "received_count", "count", "fragments_received", "n")),
        "received",
        DEFAULT_RECEIVED,
    )
    shrunk_total = _as_int(
        _pick(
            payload,
            (
                "shrunk_total",
                "small_total",
                "total_after",
                "new_total",
                "declared_total",
                "total",
            ),
        ),
        "shrunk_total",
        DEFAULT_SHRUNK_TOTAL,
    )
    _validate_chain(big_total, received_n, shrunk_total)

    # 1) 按较大总片数收下若干片；改口前完整旗必须是灭的。
    feed_steps = _setup_burst(session_key, big_total, received_n, payload)
    before = total_guard.poll_verdict(session_key)
    before_face = _compact_face(before)
    precondition_holds = (
        before["found"]
        and before["authoritative_total"] == big_total
        and before["received_count"] == received_n
        and before["is_complete"] is False
        and int(before["claimed_complete"]) == 0
    )

    # 2) 对方改口：缩小后的总片数声明进入统一守卫（甲路径唯一改口入口）。
    shrink_started = time.perf_counter()
    shrink_verdict = total_guard.apply_total_declaration(
        session_key, shrunk_total, source="cut05_reproduce"
    )
    shrink_latency_ms = round((time.perf_counter() - shrink_started) * 1000.0, 3)
    decision = shrink_verdict.get("decision") or {}

    # 3) 主写路径通道交叉验证：带缩小 total 的投喂同样被会话守卫拒收，
    #    且审计/灭旗已独立落库，外层事务回滚不影响守卫结论。
    ingest_channel: dict[str, Any] = {"attempted_total": shrunk_total, "exercised": False}
    if payload.get("probe_ingest_channel", True):
        probe_text = "cut05 改口探针片"
        try:
            _feed_fragment(
                session_key,
                seq_no=shrunk_total - 1,
                total=shrunk_total,
                text=probe_text,
                gateway_code=str(_pick(payload, ("gateway_code", "gateway"), DEFAULT_GATEWAY_CODE)),
                version_tag=str(_pick(payload, ("version_tag", "version"), DEFAULT_VERSION_TAG)),
            )
            ingest_channel.update({"rejected": False, "unexpected_accepted": True})
        except total_guard.TotalDeclarationError as exc:
            ingest_channel.update(
                {
                    "exercised": True,
                    "rejected": True,
                    "error_code": exc.code,
                    "message": str(exc),
                }
            )
        except ValueError as exc:  # 例如其它校验拒绝，同样不得写入
            ingest_channel.update(
                {"exercised": True, "rejected": True, "error_code": "value_error", "message": str(exc)}
            )

    # 4) 判定时刻 verdict 即三面同源终态（携带被拒的 attempted 改口）；
    #    再做一次独立轮询重读，证明轮询面与判定面同源一致（第二轴）。
    verdict = shrink_verdict
    poll = total_guard.poll_verdict(session_key)
    td = verdict["total_declaration"]
    cf = verdict["complete_flag"]
    pv = verdict["preview_progress"]
    fl = verdict["formal_ledger"]

    poll_consistent = (
        poll["found"]
        and poll["authoritative_total"] == verdict["authoritative_total"]
        and poll["received_count"] == verdict["received_count"]
        and poll["is_complete"] == verdict["is_complete"]
        and int(poll["claimed_complete"]) == int(cf["claimed_complete"])
        and poll["preview_progress"]["progress_percent"] == pv["progress_percent"]
        and poll["formal_ledger"]["count"] == fl["count"]
        and (poll["total_declaration"].get("last_rejected") or {}).get("code")
        == total_guard.VIOLATION_TOTAL_LT_RECEIVED
    )

    # 主写通道交叉验证是可选项；调用方显式关闭时不得影响甲路径核心不变量结论。
    channel_check_enabled = bool(payload.get("probe_ingest_channel", True))
    channel_rejected = bool(ingest_channel.get("rejected", False)) if channel_check_enabled else True

    invariants = {
        "precondition_flag_off_before_shrink": precondition_holds,
        "declaration_rejected": td["accepted"] is False
        and td["violation"] == total_guard.VIOLATION_TOTAL_LT_RECEIVED
        and td["declared_total"] == shrunk_total,
        "authoritative_total_unchanged": verdict["authoritative_total"] == big_total,
        "complete_flag_off": cf["is_complete"] is False and int(cf["claimed_complete"]) == 0,
        "preview_progress_not_full": pv["progress_full"] is False and pv["progress_percent"] < 100.0,
        "preview_matches_flag": pv["is_complete"] == cf["is_complete"] is False,
        "declaration_and_flag_agree": td["violation"] == total_guard.VIOLATION_TOTAL_LT_RECEIVED
        and cf["is_complete"] is False,
        "poll_same_source_consistent": bool(poll_consistent),
        "formal_zero_added_for_session": fl["count"] == 0,
        "no_formal_uid_for_session": session_key not in fl["message_uids"],
        "ingest_channel_rejected": channel_rejected,
        "poll_within_budget": bool(poll["timing"]["within_budget"] and verdict["timing"]["within_budget"]),
    }
    invariants["all_holds"] = all(invariants.values())

    total_latency_ms = round((time.perf_counter() - started) * 1000.0, 3)
    return {
        "status": "guarded",
        "ok": bool(invariants["all_holds"]),
        "cut": CUT_ID,
        "title": TITLE,
        "path": PATH,
        "resolution": "A_reject_shrink_extinguish_flag_zero_formal",
        "session_key": session_key,
        "params": {
            "big_total": big_total,
            "received": received_n,
            "shrunk_total": shrunk_total,
            "gateway_code": _pick(payload, ("gateway_code", "gateway"), DEFAULT_GATEWAY_CODE),
            "version_tag": _pick(payload, ("version_tag", "version"), DEFAULT_VERSION_TAG),
        },
        "precondition": before_face,
        "feed_steps": feed_steps,
        "shrink_decision": decision,
        "shrink_decision_latency_ms": shrink_latency_ms,
        "ingest_channel": ingest_channel,
        "verdict": verdict,
        "poll_verdict": poll,
        "three_surfaces": {
            "total_declaration": td,
            "complete_flag": cf,
            "preview_progress": pv,
            "formal_ledger": fl,
        },
        "invariants": invariants,
        "latency": {
            "total_scenario_ms": total_latency_ms,
            "decision_latency_ms": verdict["timing"]["decision_latency_ms"],
            "poll_latency_ms": poll["poll_elapsed_ms"],
            "budget_ms": total_guard.DECISION_BUDGET_MS,
            "within_budget": invariants["poll_within_budget"],
        },
        "note": (
            "甲路径：缩小后的总片数声明被拒收并记入审计，权威总片数保持 "
            f"{big_total}；完整旗熄灭；拼包预览按权威总片数显示 {pv['progress_percent']}% 非满；"
            "正式报文册零增。"
        ),
    }


# --------------------------------------------------------------------------- #
# 单步动作：declare / verdict / contend / meta
# --------------------------------------------------------------------------- #
def run_declare(payload: dict[str, Any]) -> dict[str, Any]:
    key = _pick(payload, ("session_key", "key", "session"), None)
    total_value = _pick(
        payload,
        ("total", "declared_total", "shrunk_total", "small_total", "new_total"),
        None,
    )
    if not key or total_value is None:
        # 没给会话/总片数时，直接跑完整标准复现。
        return run_reproduce(payload)
    total = _as_int(total_value, "total", -1)
    source = str(_pick(payload, ("source",), "cut05_action"))
    try:
        verdict = total_guard.apply_total_declaration(str(key), total, source=source)
    except total_guard.TotalDeclarationError as exc:
        return {"status": "error", "ok": False, "path": PATH, "error": exc.to_dict()}
    return {
        "status": "declared",
        "ok": True,
        "cut": CUT_ID,
        "path": PATH,
        "session_key": str(key),
        "decision": verdict.get("decision"),
        "verdict": verdict,
        "three_surfaces": {
            "total_declaration": verdict["total_declaration"],
            "complete_flag": verdict["complete_flag"],
            "preview_progress": verdict["preview_progress"],
            "formal_ledger": verdict["formal_ledger"],
        },
    }


def run_poll(payload: dict[str, Any]) -> dict[str, Any]:
    key = _pick(payload, ("session_key", "key", "session"), None)
    if not key:
        with db.transaction() as conn:
            rows = db.fetch_all(
                conn,
                """
                SELECT s.session_key, b.total_fragments, b.received_count, b.claimed_complete
                FROM completeness_bitmaps b
                JOIN burst_sessions s ON s.id = b.session_id
                ORDER BY b.updated_at DESC LIMIT 20
                """,
            )
        return {"status": "verdict_board", "path": PATH, "sessions": db.rows_to_dicts(rows)}
    verdict = total_guard.poll_verdict(str(key))
    return {"status": "verdict", "ok": bool(verdict.get("found")), "cut": CUT_ID, "path": PATH, "verdict": verdict}


def _contend_one(session_key: str, shrunk_total: int, attempt: int) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        verdict = total_guard.apply_total_declaration(
            session_key, shrunk_total, source=f"contend_{attempt}"
        )
        decision = verdict.get("decision") or {}
        return {
            "attempt": attempt,
            "accepted": bool(decision.get("accepted")),
            "code": decision.get("code"),
            "latency_ms": round((time.perf_counter() - started) * 1000.0, 3),
            "error": None,
        }
    except Exception as exc:  # 争用下任何一路都不得产生绿旗/正式标记
        return {
            "attempt": attempt,
            "accepted": False,
            "code": getattr(exc, "code", "exception"),
            "latency_ms": round((time.perf_counter() - started) * 1000.0, 3),
            "error": str(exc),
        }


def run_contention(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """两路（可配置 N 路）同时把总片数改小，验证只出现一套安全终态。"""
    payload = payload or {}
    _ensure_bootstrap()
    threads = max(2, min(32, _as_int(_pick(payload, ("threads", "concurrency", "workers")), "threads", 8)))
    big_total = _as_int(_pick(payload, ("big_total", "large_total")), "big_total", DEFAULT_BIG_TOTAL)
    received_n = _as_int(_pick(payload, ("received", "received_count")), "received", DEFAULT_RECEIVED)
    shrunk_total = _as_int(_pick(payload, ("shrunk_total", "small_total", "total")), "shrunk", DEFAULT_SHRUNK_TOTAL)
    _validate_chain(big_total, received_n, shrunk_total)

    key = _pick(payload, ("session_key", "key"), None) or f"CUT05-CONTEND-{uuid.uuid4().hex[:10]}"
    _setup_burst(key, big_total, received_n, payload)

    started = time.perf_counter()
    attempts: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=threads) as pool:
        futures = [pool.submit(_contend_one, key, shrunk_total, i) for i in range(threads)]
        for fut in as_completed(futures):
            attempts.append(fut.result())
    wall_ms = round((time.perf_counter() - started) * 1000.0, 3)

    final = total_guard.poll_verdict(key)
    fl = final["formal_ledger"]
    accepted = [a for a in attempts if a["accepted"]]
    violations = [a for a in attempts if a["code"] == total_guard.VIOLATION_TOTAL_LT_RECEIVED]
    errors = [a for a in attempts if a["error"]]
    max_latency = max((a["latency_ms"] for a in attempts), default=0.0)
    safe = (
        len(accepted) == 0
        and len(errors) == 0
        and final["complete_flag"]["is_complete"] is False
        and int(final["complete_flag"]["claimed_complete"]) == 0
        and final["authoritative_total"] == big_total
        and fl["count"] == 0
        and len(set(fl["message_uids"])) == 0
    )
    return {
        "status": "contended",
        "ok": safe,
        "cut": CUT_ID,
        "title": TITLE,
        "path": PATH,
        "session_key": key,
        "threads": threads,
        "attempts_total": len(attempts),
        "attempts_accepted": len(accepted),
        "attempts_violation_rejected": len(violations),
        "attempts_errors": len(errors),
        "attempt_results": sorted(attempts, key=lambda a: a["attempt"]),
        "wall_ms": wall_ms,
        "max_attempt_latency_ms": max_latency,
        "budget_ms": total_guard.DECISION_BUDGET_MS,
        "within_budget": max_latency <= total_guard.DECISION_BUDGET_MS,
        "final_verdict": final,
        "formal_markers": fl,
        "invariants": {
            "no_path_marked_complete": final["complete_flag"]["is_complete"] is False,
            "flag_column_off": int(final["complete_flag"]["claimed_complete"]) == 0,
            "authoritative_total_unchanged": final["authoritative_total"] == big_total,
            "formal_ledger_zero_markers": fl["count"] == 0,
            "no_duplicate_complete_markers": len(set(fl["message_uids"])) == fl["count"],
        },
    }


def contract() -> dict[str, Any]:
    return {
        "status": "contract",
        "task_id": TASK_ID,
        "cut": CUT_ID,
        "title": TITLE,
        "path": PATH,
        "locked": True,
        "rule": "declared_total_lt_received_forbids_complete",
        "actions": ["reproduce", "declare", "verdict", "contend", "meta"],
        "canonical_chain": {
            "big_total": DEFAULT_BIG_TOTAL,
            "received": DEFAULT_RECEIVED,
            "shrunk_total": DEFAULT_SHRUNK_TOTAL,
            "relation": "shrunk_total < received < big_total",
        },
        "surfaces": ["total_declaration", "complete_flag", "preview_progress", "formal_ledger"],
        "decision_budget_ms": total_guard.DECISION_BUDGET_MS,
        "landing_outcome": "reject_shrink; authoritative total unchanged; flag extinguished; formal zero-add; journal audit only",
    }


def _dispatch(payload: dict[str, Any]) -> dict[str, Any]:
    action = str(payload.get("action") or "reproduce").strip().lower()
    if action in ("reproduce", "run", "scenario", "default", "canonical"):
        return run_reproduce(payload)
    if action in ("declare", "shrink", "declaration", "redeclare"):
        return run_declare(payload)
    if action in ("verdict", "poll", "status", "probe"):
        return run_poll(payload)
    if action in ("contend", "contention", "race", "concurrent"):
        return run_contention(payload)
    if action in ("meta", "contract", "help", "info"):
        return contract()
    # 宽容形态：直接带会话键与总片数的改口载荷。
    if payload.get("session_key") and _pick(payload, ("total", "declared_total", "shrunk_total"), None) is not None:
        return run_declare(payload)
    return run_reproduce(payload)


def handle(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """``POST /api/cuts/cut05`` 统一入口（保持与其它 cut 桩相同的签名）。"""
    payload = payload or {}
    try:
        result = _dispatch(payload)
    except (ValueError, total_guard.TotalDeclarationError) as exc:
        result = {
            "status": "error",
            "ok": False,
            "cut": CUT_ID,
            "path": PATH,
            "error": {"code": getattr(exc, "code", "bad_request"), "message": str(exc)},
        }
    if isinstance(result, dict):
        result.setdefault("task_id", TASK_ID)
    return result


# --------------------------------------------------------------------------- #
# 额外 HTTP 路由：轮询判定 + 争用演练（挂在 /api/cuts 前缀下）
# --------------------------------------------------------------------------- #
@router.get("/cut05/verdict/{session_key}")
def http_verdict(session_key: str) -> dict[str, Any]:
    verdict = total_guard.poll_verdict(session_key)
    return {"task_id": TASK_ID, "cut": CUT_ID, "title": TITLE, "status": "verdict", "path": PATH, **verdict}


@router.post("/cut05/contend")
def http_contend(body: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"task_id": TASK_ID, "cut": CUT_ID, "title": TITLE, **run_contention(body or {})}
