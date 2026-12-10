"""Completeness bitmap for burst fragment reassembly."""

from __future__ import annotations

import math
import sqlite3
from typing import Any

from backend.fragrelay import db
from backend.fragrelay.burst import total_guard


def _mask_bytes(total: int) -> int:
    return max(1, math.ceil(total / 8))


def _empty_mask(total: int) -> bytes:
    return bytes(_mask_bytes(total))


def _set_bit(mask: bytearray, seq_no: int) -> None:
    byte_index = seq_no // 8
    bit_index = seq_no % 8
    mask[byte_index] |= 1 << bit_index


def _count_bits(mask: bytes, total: int) -> int:
    count = 0
    for seq in range(total):
        byte_index = seq // 8
        bit_index = seq % 8
        if mask[byte_index] & (1 << bit_index):
            count += 1
    return count


def _is_complete(mask: bytes, total: int) -> bool:
    return _count_bits(mask, total) >= total


def ensure_bitmap(conn: sqlite3.Connection, session_id: int, total: int) -> None:
    row = db.fetch_one(conn, "SELECT id FROM completeness_bitmaps WHERE session_id=?", (session_id,))
    if row:
        return
    db.execute(
        conn,
        """
        INSERT INTO completeness_bitmaps(session_id, total_fragments, received_mask, received_count)
        VALUES (?,?,?,0)
        """,
        (session_id, total, sqlite3.Binary(_empty_mask(total))),
    )


def mark_received(conn: sqlite3.Connection, session_id: int, seq_no: int, total: int) -> None:
    ensure_bitmap(conn, session_id, total)
    row = db.fetch_one(conn, "SELECT * FROM completeness_bitmaps WHERE session_id=?", (session_id,))
    if not row:
        return
    # cut05：位图总片数在创建时锁定。任何后续调用带入的不同 total 都属于
    # 「中途改口」，绝不能用缩小后的 total 重算 received/complete 把完整旗点亮。
    locked_total = int(row["total_fragments"])
    if int(total) != locked_total:
        mask_now = bytearray(row["received_mask"])
        have = _count_bits(bytes(mask_now), locked_total)
        if int(total) < max(have, int(row["received_count"])):
            raise total_guard.TotalDeclarationError(
                f"总片数改口为 {total} 小于已收 {have} 片，禁止标完整",
                code=total_guard.VIOLATION_TOTAL_LT_RECEIVED,
                declared_total=int(total),
                authoritative_total=locked_total,
                received_count=have,
            )
        raise ValueError(f"总片数与位图锁定值不一致：声明 {total} / 锁定 {locked_total}")
    if seq_no < 0 or seq_no >= locked_total:
        raise ValueError("序号超出总片数")
    mask = bytearray(row["received_mask"])
    _set_bit(mask, seq_no)
    received = _count_bits(bytes(mask), locked_total)
    complete_flag = 1 if _is_complete(bytes(mask), locked_total) else 0
    db.execute(
        conn,
        """
        UPDATE completeness_bitmaps
        SET received_mask=?, received_count=?, claimed_complete=?, updated_at=datetime('now')
        WHERE session_id=?
        """,
        (sqlite3.Binary(bytes(mask)), received, complete_flag, session_id),
    )


def snapshot(conn: sqlite3.Connection, session_id: int) -> dict[str, Any]:
    """位图快照；齐套真值统一由 cut05 守卫的同源 verdict 派生。"""
    verdict = total_guard.unified_verdict(conn, session_id)
    if not verdict.get("found"):
        return {
            "session_id": session_id,
            "total_fragments": 0,
            "received_count": 0,
            "is_complete": False,
            "mask_hex": "",
            "missing": [],
        }
    return {
        "session_id": session_id,
        "total_fragments": verdict["authoritative_total"],
        "received_count": verdict["received_count"],
        "claimed_complete": bool(verdict["claimed_complete"]),
        "is_complete": verdict["is_complete"],
        "mask_hex": verdict["mask_hex"],
        "missing": verdict["missing"],
        # —— cut05 三面同源：拼包预览进度面字段 ——
        "progress_ratio": verdict["progress_ratio"],
        "progress_percent": verdict["progress_percent"],
        "progress_full": verdict["progress_full"],
        "overflow": verdict["overflow"],
        "violation": verdict["violation"],
        "declared_total": verdict["declared_total"],
        "accepted_declaration": verdict["accepted_declaration"],
        "last_rejected": verdict["total_declaration"].get("last_rejected"),
        "warning": verdict["preview_progress"]["warning"],
    }


def missing_indices(mask: bytes, total: int) -> list[int]:
    out: list[int] = []
    for seq in range(total):
        byte_index = seq // 8
        bit_index = seq % 8
        if not (mask[byte_index] & (1 << bit_index)):
            out.append(seq)
    return out


def force_claim_complete(conn: sqlite3.Connection, session_id: int) -> dict[str, Any]:
    """Internal helper for airperf green-flag checks — does not promote alone."""
    row = db.fetch_one(conn, "SELECT * FROM completeness_bitmaps WHERE session_id=?", (session_id,))
    if not row:
        raise ValueError("无位图")
    db.execute(
        conn,
        "UPDATE completeness_bitmaps SET claimed_complete=1, updated_at=datetime('now') WHERE session_id=?",
        (session_id,),
    )
    return snapshot(conn, session_id)


def bitmap_summary_for_board(conn: sqlite3.Connection, limit: int = 30) -> list[dict[str, Any]]:
    rows = db.fetch_all(
        conn,
        """
        SELECT b.session_id, s.session_key, b.total_fragments, b.received_count, b.claimed_complete,
               s.state, g.callsign
        FROM completeness_bitmaps b
        JOIN burst_sessions s ON s.id = b.session_id
        JOIN mesh_gateways g ON g.id = s.gateway_id
        ORDER BY b.updated_at DESC LIMIT ?
        """,
        (limit,),
    )
    result = []
    for row in rows:
        snap = snapshot(conn, int(row["session_id"]))
        item = db.row_to_dict(row) or {}
        item["is_complete"] = snap["is_complete"]
        item["missing"] = snap.get("missing", [])
        item["progress_percent"] = snap.get("progress_percent")
        item["progress_full"] = snap.get("progress_full")
        item["overflow"] = snap.get("overflow", False)
        item["violation"] = snap.get("violation")
        item["accepted_declaration"] = snap.get("accepted_declaration", True)
        item["warning"] = snap.get("warning")
        result.append(item)
    return result