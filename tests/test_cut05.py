"""fragrelay-05 / cut05「总片数小于已收禁标完整」甲路径回归测试。

覆盖任务书全部验收点：
* 标准复现链 8 大片数收 6 片（改口前旗灭）→ 改口 3（< 已收）；
* 甲路径：拒收改口、权威总片数不变、完整旗熄灭、正式报文零增；
* 总片数声明 / 完整旗 / 拼包预览进度三面同源一致；
* 主写路径 /api/burst/ingest 携带缩小 total 同样被拒（HTTP 400）；
* 被旧脆弱逻辑误亮的完整旗可被守卫校准熄灭且不升册；
* 多路并发改口不产生两套完整标记；
* 改口轮询判定延迟在预算内（第二轴）。
"""

from __future__ import annotations

import base64
import hashlib
import statistics
import threading

import pytest
from fastapi.testclient import TestClient

from backend.fragrelay import db
from backend.fragrelay.app import app
from backend.fragrelay.burst import bitmap, total_guard
from backend.fragrelay.burst.cuts import cut05_total_lt_received as cut05
from backend.fragrelay.seed import bootstrap_database


BIG = 8
RECEIVED = 6
SMALL = 3


def _checksum(seq: int, raw: bytes) -> str:
    h = hashlib.sha256()
    h.update(str(seq).encode())
    h.update(raw)
    return h.hexdigest()


def _ingest_body(key: str, seq: int, total: int, text: str = "cut05 片") -> dict:
    raw = text.encode("utf-8")
    return {
        "session_key": key,
        "seq_no": seq,
        "total": total,
        "payload_b64": base64.b64encode(raw).decode(),
        "checksum_hex": _checksum(seq, raw),
        "gateway_code": "GW-NORTH-01",
        "version_tag": "mesh-burst-v3",
    }


def _login(client: TestClient) -> str:
    res = client.post("/api/auth/login", json={"username": "mesh01", "password": "mesh01"})
    assert res.status_code == 200, res.text
    return res.json()["token"]


def _assert_canonical_safe(result: dict, key: str) -> None:
    """对一次 cut05 复现/判定结果做统一的终态断言。"""
    assert result["path"] == "A"
    assert result["ok"] is True, result.get("invariants")
    inv = result["invariants"]
    for name, value in inv.items():
        assert value is True, f" invariant {name} not held: {inv}"

    verdict = result["verdict"]
    td = verdict["total_declaration"]
    cf = verdict["complete_flag"]
    pv = verdict["preview_progress"]
    fl = verdict["formal_ledger"]

    # 总片数声明面：缩小声明被拒，权威值锁定为大总片数。
    assert td["accepted"] is False
    assert td["violation"] == total_guard.VIOLATION_TOTAL_LT_RECEIVED
    assert td["declared_total"] == SMALL
    assert td["authoritative_total"] == BIG
    assert td["received_count"] == RECEIVED

    # 完整旗面：必须灭（存储列与真值双 false）。
    assert cf["is_complete"] is False
    assert int(cf["claimed_complete"]) == 0
    assert cf["stale_claim"] is False

    # 拼包预览进度面：75% 非满，绝不画满。
    assert pv["is_complete"] is False
    assert pv["progress_full"] is False
    assert pv["progress_percent"] == pytest.approx(75.0)
    assert pv["progress_percent"] < 100.0
    assert pv["expected_total"] == BIG
    assert pv["received_parts"] == RECEIVED

    # 正式报文册面：该会话零标记。
    assert fl["count"] == 0
    assert key not in fl["message_uids"]

    # 延迟预算。
    assert verdict["timing"]["within_budget"] is True
    assert verdict["timing"]["decision_latency_ms"] <= total_guard.DECISION_BUDGET_MS


# --------------------------------------------------------------------------- #
# 1) 处理器级标准复现（默认载荷也能跑）
# --------------------------------------------------------------------------- #
def test_cut05_canonical_reproduce_path_a(fresh_db):
    key = "CUT05-TEST-CANON"
    result = cut05.handle(
        {
            "action": "reproduce",
            "session_key": key,
            "big_total": BIG,
            "received": RECEIVED,
            "shrunk_total": SMALL,
        }
    )
    _assert_canonical_safe(result, key)

    # 改口前确实旗灭。
    assert result["precondition"]["is_complete"] is False
    assert result["precondition"]["claimed_complete"] == 0
    assert all(step["bitmap_is_complete"] is False for step in result["feed_steps"])
    assert all(step["promoted"] is False for step in result["feed_steps"])

    # 数据库终态与响应同源。
    with db.transaction() as conn:
        sess = db.fetch_one(conn, "SELECT total_fragments, state FROM burst_sessions WHERE session_key=?", (key,))
        bm = db.fetch_one(
            conn,
            "SELECT total_fragments, received_count, claimed_complete FROM completeness_bitmaps WHERE session_id=(SELECT id FROM burst_sessions WHERE session_key=?)",
            (key,),
        )
        frag_count = db.fetch_one(
            conn,
            "SELECT COUNT(*) AS c FROM fragment_ingress WHERE session_id=(SELECT id FROM burst_sessions WHERE session_key=?)",
            (key,),
        )["c"]
        formal = db.fetch_one(conn, "SELECT COUNT(*) AS c FROM formal_messages WHERE message_uid=?", (key,))["c"]
        codes = [
            r["event_code"]
            for r in db.fetch_all(
                conn,
                "SELECT event_code FROM reassembly_journal WHERE session_id=(SELECT id FROM burst_sessions WHERE session_key=?) ORDER BY id",
                (key,),
            )
        ]
    assert int(sess["total_fragments"]) == BIG
    assert sess["state"] == "open"
    assert int(bm["total_fragments"]) == BIG
    assert int(bm["received_count"]) == RECEIVED
    assert int(bm["claimed_complete"]) == 0
    assert int(frag_count) == RECEIVED
    assert int(formal) == 0
    assert "total_shrink_rejected" in codes


def test_cut05_default_empty_payload_runs_guarded_scenario(fresh_db):
    result = cut05.handle({})
    assert result["status"] == "guarded"
    assert result["path"] == "A"
    assert result["ok"] is True
    assert result["session_key"].startswith("CUT05-REPRO-")
    assert result["invariants"]["all_holds"] is True


def test_cut05_invalid_chain_reported_not_crash(fresh_db):
    # small 不小于 received 时不构成 cut05 复现链，handle 返回结构化错误。
    result = cut05.handle({"action": "reproduce", "session_key": "BAD-CHAIN", "big_total": 4, "received": 2, "shrunk_total": 3})
    assert result["status"] == "error"
    assert result["ok"] is False
    assert "复现链" in result["error"]["message"]


def test_reproduce_without_optional_ingest_probe_still_all_holds(fresh_db):
    # 关闭可选的主写通道交叉探针时，甲路径核心不变量仍须全部成立（ok=True）。
    result = cut05.handle(
        {
            "action": "reproduce",
            "session_key": "CUT05-NO-PROBE",
            "probe_ingest_channel": False,
        }
    )
    assert result["ok"] is True, result["invariants"]
    assert result["invariants"]["ingest_channel_rejected"] is True
    assert result["invariants"]["all_holds"] is True


# --------------------------------------------------------------------------- #
# 2) HTTP：cut05 入口 + 轮询路由 + 争用路由
# --------------------------------------------------------------------------- #
@pytest.fixture()
def cut_client(tmp_path, monkeypatch):
    monkeypatch.setenv("FRAGRELAY_DB", str(tmp_path / "cut05_api.sqlite"))
    db.reset_database_for_tests()
    bootstrap_database()
    return TestClient(app)


def test_cut05_http_reproduce_and_poll_same_source(cut_client):
    res = cut_client.post(
        "/api/cuts/cut05",
        json={"action": "reproduce", "session_key": "CUT05-HTTP-1", "big_total": BIG, "received": RECEIVED, "shrunk_total": SMALL},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    _assert_canonical_safe(body, "CUT05-HTTP-1")

    poll = cut_client.get("/api/cuts/cut05/verdict/CUT05-HTTP-1")
    assert poll.status_code == 200, poll.text
    v = poll.json()
    assert v["found"] is True
    assert v["path"] == "A"
    assert v["authoritative_total"] == BIG
    assert v["received_count"] == RECEIVED
    assert v["is_complete"] is False
    assert int(v["claimed_complete"]) == 0
    assert v["progress_percent"] == pytest.approx(75.0)
    assert v["progress_full"] is False
    assert v["formal_ledger"]["count"] == 0
    assert v["timing"]["decision_latency_ms"] <= total_guard.DECISION_BUDGET_MS
    # 轮询面能看到最近一次拒收改口的审计事实。
    assert v["total_declaration"]["last_rejected"]["code"] == total_guard.VIOLATION_TOTAL_LT_RECEIVED


def test_cut05_http_contention_no_double_markers(cut_client):
    res = cut_client.post(
        "/api/cuts/cut05/contend",
        json={"session_key": "CUT05-HTTP-CONTEND", "threads": 8, "big_total": BIG, "received": RECEIVED, "shrunk_total": SMALL},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["ok"] is True, body
    assert body["threads"] == 8
    assert body["attempts_accepted"] == 0
    assert body["attempts_violation_rejected"] == 8
    assert body["attempts_errors"] == 0
    assert body["formal_markers"]["count"] == 0
    assert body["invariants"]["formal_ledger_zero_markers"] is True
    assert body["within_budget"] is True


def test_cut05_post_without_body_defaults(cut_client):
    res = cut_client.post("/api/cuts/cut05")
    assert res.status_code == 200
    body = res.json()
    assert body["cut"] == "cut05_total_lt_received"
    assert body["status"] == "guarded"
    assert body["ok"] is True


# --------------------------------------------------------------------------- #
# 3) 主写路径：HTTP 投喂携带缩小 total 必须 400 且状态安全
# --------------------------------------------------------------------------- #
def test_main_ingest_shrink_rejected_over_http(cut_client):
    token = _login(cut_client)
    headers = {"Authorization": f"Bearer {token}"}
    key = "CUT05-MAIN-INGEST"
    for seq in range(RECEIVED):
        r = cut_client.post("/api/burst/ingest", json=_ingest_body(key, seq, BIG, f"主链路片{seq}"), headers=headers)
        assert r.status_code == 200, r.text
        assert r.json()["bitmap"]["is_complete"] is False

    # 改口：total 缩到 3（< 已收 6）。
    shrink = cut_client.post("/api/burst/ingest", json=_ingest_body(key, SMALL - 1, SMALL, "改口探针"), headers=headers)
    assert shrink.status_code == 400
    assert "总片数" in shrink.json()["detail"]

    # 预览接口（拼包预览页数据源）三面一致。
    preview = cut_client.get(f"/api/preview/{key}", headers=headers)
    assert preview.status_code == 200, preview.text
    data = preview.json()
    bm = data["bitmap"]
    assert bm["total_fragments"] == BIG
    assert bm["received_count"] == RECEIVED
    assert bm["is_complete"] is False
    assert int(bm["claimed_complete"]) == 0
    assert bm["progress_percent"] == pytest.approx(75.0)
    assert bm["progress_full"] is False
    assert data["verdict"]["complete_flag"]["is_complete"] is False

    # 正式报文册没有该会话的任何标记；种子报文仍在。
    formal = cut_client.get("/api/formal/messages", headers=headers)
    assert formal.status_code == 200
    uids = [m["message_uid"] for m in formal.json()]
    assert key not in uids
    assert "MSG-SEED-001" in uids

    # 位图看板同源。
    board = cut_client.get("/api/bitmap/board", headers=headers)
    row = next(r for r in board.json() if r["session_key"] == key)
    assert row["total_fragments"] == BIG
    assert row["received_count"] == RECEIVED
    assert row["is_complete"] is False
    assert row["progress_full"] is False


# --------------------------------------------------------------------------- #
# 4) 旧脆弱路径误亮的完整旗，守卫必须能熄灭且阻止升册
# --------------------------------------------------------------------------- #
def test_guard_extinguishes_stale_lit_flag_and_blocks_promotion(fresh_db):
    key = "CUT05-STALE-FLAG"
    for seq in range(RECEIVED):
        from backend.fragrelay.burst import fragment

        fragment.burst_feed_from_json(_ingest_body(key, seq, BIG, f"旧旗片{seq}"))

    with db.transaction() as conn:
        sid = int(
            db.fetch_one(conn, "SELECT id FROM burst_sessions WHERE session_key=?", (key,))["id"]
        )
        # 模拟缺陷版本用缩小总片数重算后把 claimed_complete 误置 1。
        db.execute(conn, "UPDATE completeness_bitmaps SET claimed_complete=1 WHERE session_id=?", (sid,))

    verdict = total_guard.apply_total_declaration(key, SMALL, source="regression")
    # 守卫在同一判定事务内已把误亮的旗校准熄灭：decision.flag_changed 记录了翻转。
    assert verdict["decision"]["flag_changed"] is True
    assert verdict["complete_flag"]["is_complete"] is False
    assert int(verdict["complete_flag"]["claimed_complete"]) == 0

    with db.transaction() as conn:
        bm = db.fetch_one(conn, "SELECT claimed_complete FROM completeness_bitmaps WHERE session_id=?", (sid,))
        from backend.fragrelay.relay import promoter

        promoted = promoter.try_promote_session(conn, sid)
        formal = db.fetch_one(conn, "SELECT COUNT(*) AS c FROM formal_messages WHERE session_id=?", (sid,))["c"]
        journal_rows = db.fetch_all(
            conn,
            "SELECT event_code, detail_json FROM reassembly_journal WHERE session_id=? ORDER BY id",
            (sid,),
        )
    assert int(bm["claimed_complete"]) == 0
    assert promoted is None
    assert int(formal) == 0
    codes = [r["event_code"] for r in journal_rows]
    assert "complete_flag_reconciled" in codes
    assert "total_shrink_rejected" in codes
    reconcile_detail = next(
        r["detail_json"] for r in journal_rows if r["event_code"] == "complete_flag_reconciled"
    )
    assert '"from_claimed_complete": 1' in reconcile_detail
    assert '"to_claimed_complete": 0' in reconcile_detail


# --------------------------------------------------------------------------- #
# 5) 多线程同时改口（直接守卫层），终态唯一且安全
# --------------------------------------------------------------------------- #
def test_concurrent_shrink_declarations_single_safe_terminal(fresh_db):
    key = "CUT05-THREADS"
    cut05.handle({"action": "reproduce", "session_key": key, "probe_ingest_channel": False})
    # reproduce 已完成一次 3 改口；再起 10 路并发改口。
    outcomes: list[dict] = []
    lock = threading.Lock()

    def worker(i: int) -> None:
        v = total_guard.apply_total_declaration(key, SMALL, source=f"thread-{i}")
        with lock:
            outcomes.append(
                {
                    "i": i,
                    "accepted": v["decision"]["accepted"],
                    "code": v["decision"]["code"],
                    "flag": v["complete_flag"]["claimed_complete"],
                    "complete": v["is_complete"],
                    "formal": v["formal_ledger"]["count"],
                }
            )

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(outcomes) == 10
    assert all(o["accepted"] is False for o in outcomes)
    assert all(o["code"] == total_guard.VIOLATION_TOTAL_LT_RECEIVED for o in outcomes)
    assert all(o["flag"] == 0 and o["complete"] is False and o["formal"] == 0 for o in outcomes)

    final = total_guard.poll_verdict(key)
    assert final["complete_flag"]["claimed_complete"] == 0
    assert final["formal_ledger"]["count"] == 0
    with db.transaction() as conn:
        formal_rows = db.fetch_all(conn, "SELECT id, message_uid FROM formal_messages WHERE session_id=(SELECT id FROM burst_sessions WHERE session_key=?)", (key,))
    assert len(formal_rows) == 0


# --------------------------------------------------------------------------- #
# 6) 三面同源：所有读面在同一终态上一致
# --------------------------------------------------------------------------- #
def test_three_surfaces_same_source_across_read_apis(fresh_db):
    from backend.fragrelay.burst import fragment

    key = "CUT05-SAME-SOURCE"
    cut05.handle({"action": "reproduce", "session_key": key, "probe_ingest_channel": False})

    exported = fragment.export_session_fragments(key)
    bm = exported["bitmap"]
    guard_v = exported["verdict"]
    with db.transaction() as conn:
        snap = bitmap.snapshot(conn, int(exported["session"]["id"]))
        board = bitmap.bitmap_summary_for_board(conn)
    board_row = next(r for r in board if r["session_key"] == key)
    polled = total_guard.poll_verdict(key)

    for face in (bm, snap, guard_v, polled, board_row):
        assert face["is_complete"] is False
        assert int(face.get("claimed_complete", 0) or 0) == 0
    assert bm["total_fragments"] == snap["total_fragments"] == guard_v["authoritative_total"] == BIG
    assert bm["received_count"] == snap["received_count"] == guard_v["received_count"] == RECEIVED
    assert bm["progress_percent"] == snap["progress_percent"] == guard_v["progress_percent"] == pytest.approx(75.0)
    assert board_row["is_complete"] is False
    assert board_row["progress_full"] is False
    # 存储的预览行同样是灭旗。
    with db.transaction() as conn:
        prev = db.fetch_one(conn, "SELECT is_complete FROM reassembly_preview WHERE session_id=(SELECT id FROM burst_sessions WHERE session_key=?)", (key,))
    assert int(prev["is_complete"]) == 0


# --------------------------------------------------------------------------- #
# 7) 轮询判定延迟预算（第二轴）
# --------------------------------------------------------------------------- #
def test_poll_decision_latency_within_budget(fresh_db):
    key = "CUT05-LATENCY"
    cut05.handle({"action": "reproduce", "session_key": key, "probe_ingest_channel": False})
    latencies = []
    for _ in range(30):
        v = total_guard.poll_verdict(key)
        latencies.append(v["timing"]["decision_latency_ms"])
    assert max(latencies) <= total_guard.DECISION_BUDGET_MS
    assert statistics.median(latencies) < 50.0
    assert all(v["timing"]["within_budget"] for v in (total_guard.poll_verdict(key),))


# --------------------------------------------------------------------------- #
# 8) 契约：锁定甲路径，不存在乙路径草稿/复核混用面
# --------------------------------------------------------------------------- #
def test_path_a_contract_locked(fresh_db):
    meta = cut05.contract()
    assert meta["task_id"] == "fragrelay-05"
    assert meta["path"] == "A" and meta["locked"] is True
    assert meta["landing_outcome"].startswith("reject_shrink")
    result = cut05.handle({"action": "meta"})
    assert result["task_id"] == "fragrelay-05"
    assert result["path"] == "A"
    # 甲路径不引入隔离草稿表；schema 中只有既有表 + 审计日志。
    with db.transaction() as conn:
        tables = {r[0] for r in db.fetch_all(conn, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "cut05_isolated_drafts" not in tables
    assert "cut05_review_queue" not in tables
