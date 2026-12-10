# FragRelay（46-fragrelay）

**所属领域**：系统与存储  
**子方向**：畸形字节流对抗编解码 — 应急 Mesh 通信行业  
**帧机理**：分片突发 + 齐套位图重装（非 TLV、非 COBS/SLIP、非定宽 XOR 梳）

## 产品页面

登录 · 突发片投喂 · 拼包预览 · 正式报文册 · 残片冷库 · 空口时延板

## 一键起栈（交付）

```bash
docker compose up -d --build
```

浏览器访问：<http://localhost:15011>  
默认操作员：`mesh01` / `mesh01`  
SQLite 路径：环境变量 `FRAGRELAY_DB`（默认 `data/fragrelay.sqlite`）

## 本地开发

```bash
pip install -r requirements.txt
set FRAGRELAY_DB=data/fragrelay.sqlite   # Windows
python -m uvicorn backend.fragrelay.app:app --reload --port 15011
pytest
```

## 主链路

1. 操作员登录 Mesh 控制台  
2. 向网关投喂分片（序号 + 总片数 + 载荷 + 校验和）  
3. 位图累计齐套后在《正式报文册》升册（种子演示会话 `MSG-SEED-001`）  
4. 超时残片进入《残片冷库》；空口样本记入《空口时延板》

## 十五刀空桩

见根目录 `CUTS.md`；`POST /api/cuts/cut01` … `cut15` 默认返回 `pending`。

### cut05 已接线（fragrelay-05，当班选定甲路径 Path A，锁定不混用）

主链路不变量：**声明总片数 < 已收片数时，禁止标完整**。

- 权威总片数在会话首次打开时锁定（`burst_sessions.total_fragments` 与
  `completeness_bitmaps.total_fragments`）；中途改口一律经
  `backend/fragrelay/burst/total_guard.py` 判定，缩小声明被拒收且不改权威值，
  完整旗强制熄灭（`claimed_complete=0 / is_complete=False`），正式报文册零增，
  仅在 `reassembly_journal` 留 `total_shrink_rejected` / `complete_flag_reconciled` 审计。
- 总片数声明、完整旗、拼包预览进度三面全部由 `total_guard.unified_verdict` 同源派生；
  位图快照、`/api/preview/{key}`、`/api/bitmap/board`、cut05 响应共用同一结论，
  进度按权威总片数计算并封顶 100%，已收多于改口总片数时绝不画满。
- 并发改口在 `BEGIN IMMEDIATE` 写事务内串行；升册另有同源兜底 +
  `formal_messages.message_uid` 唯一约束，争用下不会出现两套完整标记。
- 接口：
  - `POST /api/cuts/cut05`：`{"action":"reproduce"}` 跑标准复现链
    （默认 8 大片数收 6 片 → 改口 3）；`action=declare` 单步改口；
    `action=verdict` 轮询；`action=contend` 多路争用演练；`action=meta` 契约。
  - `GET /api/cuts/cut05/verdict/{session_key}`：改口轮询判定（返回实测延迟与预算 500ms）。
  - `POST /api/cuts/cut05/contend`：N 路并发改口演练。
- 前端「拼包预览」页新增三面同源进度条/旗标/拒收告警与「刀05 验收演习」面板。
- 回归：`pytest tests/test_cut05.py`（13 例，含 HTTP、并发、旧亮旗修复、延迟预算）。

## 后端布局

`backend/fragrelay/`：`app.py`、`db.py`、`auth.py`、`seed.py`、`burst/`（`fragment.py`、`bitmap.py` + 15 cuts）、`mesh/`、`coldfrag/`、`airperf/`、`relay/`、`routes/`、`cut_registry.py`

## 端口与 compose

- 宿主机与容器均暴露 **15011**
- compose 将命名卷挂载到 `/app/data`，与 `FRAGRELAY_DB` 默认路径一致