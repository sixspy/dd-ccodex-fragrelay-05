const { createApp, ref, computed, onMounted, watch } = Vue;

function useApi(tokenRef) {
  async function api(path, opts = {}) {
    const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
    if (tokenRef.value) headers['Authorization'] = 'Bearer ' + tokenRef.value;
    const res = await fetch(path, { ...opts, headers });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || res.statusText || '请求失败');
    return data;
  }
  return { api };
}

const PAGE_META = [
  { id: 'login', title: '登录' },
  { id: 'burst', title: '突发片投喂' },
  { id: 'preview', title: '拼包预览' },
  { id: 'formal', title: '正式报文册' },
  { id: 'cold', title: '残片冷库' },
  { id: 'airperf', title: '空口时延板' },
];


function fmtLatency_0(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_1(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_2(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_3(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_4(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_5(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_6(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_7(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_8(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_9(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_10(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_11(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_12(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_13(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_14(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_15(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_16(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_17(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_18(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_19(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_20(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_21(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_22(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_23(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_24(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_25(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_26(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_27(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_28(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_29(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_30(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_31(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_32(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_33(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_34(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_35(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_36(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_37(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_38(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_39(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


createApp({
  setup() {
    const token = ref(localStorage.getItem('fragrelay_token') || '');
    const page = ref(token.value ? 'burst' : 'login');
    const operator = ref(null);
    const error = ref('');
    const loading = ref(false);
    const { api } = useApi(token);

    const loginForm = ref({ username: 'mesh01', password: 'mesh01' });
    const gateways = ref([]);
    const recentFrags = ref([]);
    const openSessions = ref([]);
    const bitmapBoard = ref([]);
    const formalList = ref([]);
    const coldData = ref({ items: [], summary: {} });
    const airRows = ref([]);
    const previewKey = ref('MSG-SEED-001');
    const previewData = ref(null);

    // cut05（fragrelay-05）甲路径验收演习：总片数小于已收 ⇒ 禁标完整
    const cut05 = ref({ running: false, result: null, error: '' });
    const cut05PollKey = ref('');
    const cut05Poll = ref(null);
    const cut05PollMs = ref(null);

    const burstForm = ref({
      session_key: 'MSG-LIVE-' + Date.now(),
      seq_no: 0,
      total: 3,
      payload_b64: '',
      checksum_hex: '',
      gateway_code: 'GW-NORTH-01',
      version_tag: 'mesh-burst-v3',
      payload_text: '第一片载荷',
    });

    async function doLogin() {
      error.value = '';
      loading.value = true;
      try {
        const data = await api('/api/auth/login', {
          method: 'POST',
          body: JSON.stringify(loginForm.value),
        });
        token.value = data.token;
        localStorage.setItem('fragrelay_token', data.token);
        operator.value = data;
        page.value = 'burst';
        await refreshAll();
      } catch (e) {
        error.value = e.message;
      } finally {
        loading.value = false;
      }
    }

    function logout() {
      token.value = '';
      localStorage.removeItem('fragrelay_token');
      operator.value = null;
      page.value = 'login';
    }

    async function refreshGateways() {
      gateways.value = await api('/api/mesh/gateways');
    }

    async function refreshBurst() {
      recentFrags.value = await api('/api/burst/recent');
      openSessions.value = await api('/api/mesh/sessions/open');
      bitmapBoard.value = await api('/api/bitmap/board');
    }

    async function refreshFormal() {
      formalList.value = await api('/api/formal/messages');
    }

    async function refreshCold() {
      coldData.value = await api('/api/cold/list');
    }

    async function refreshAir() {
      airRows.value = await api('/api/airperf/board');
    }

    function decodePayloadB64(b64) {
      if (!b64) return '';
      try {
        const bin = atob(String(b64).replace(/\s+/g, ''));
        const bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
        return new TextDecoder('utf-8', { fatal: false }).decode(bytes);
      } catch (e) {
        return '[载荷无法解码]';
      }
    }

    function previewAssembledText(data) {
      if (!data || !Array.isArray(data.fragments)) return '';
      return data.fragments
        .slice()
        .sort((a, b) => (a.seq_no || 0) - (b.seq_no || 0))
        .map((f) => decodePayloadB64(f.payload_b64))
        .join('');
    }

    function bitmapLabel(bm) {
      if (!bm) return '—/—';
      return (bm.received_count ?? 0) + '/' + (bm.total_fragments ?? 0);
    }

    function missingLabel(bm) {
      if (!bm || !Array.isArray(bm.missing) || !bm.missing.length) return '无';
      return bm.missing.join(',');
    }

    // ---- cut05 三面同源展示辅助：进度只按权威总片数计算，封顶 100% ----
    function previewProgressPercent(bm) {
      if (!bm) return 0;
      if (typeof bm.progress_percent === 'number') return Math.max(0, Math.min(100, bm.progress_percent));
      const t = Number(bm.total_fragments || 0);
      const r = Number(bm.received_count || 0);
      if (t <= 0) return 0;
      return Math.max(0, Math.min(100, Math.round((r / t) * 100)));
    }

    function previewBarClass(bm) {
      if (!bm) return 'partial';
      if (bm.is_complete && bm.progress_full) return 'full';
      const rej = bm.last_rejected;
      if (bm.violation === 'total_lt_received' || bm.overflow || bm.accepted_declaration === false
          || (rej && rej.code === 'total_lt_received')) {
        return 'violation';
      }
      return 'partial';
    }

    function previewFlagText(bm) {
      if (!bm) return '无数据';
      if (bm.is_complete) return '完整旗：亮（齐套）';
      const rej = bm.last_rejected;
      if ((bm.violation === 'total_lt_received' || bm.accepted_declaration === false)
          || (rej && rej.code === 'total_lt_received')) {
        return '完整旗：灭（改口总片数小于已收，已拒收）';
      }
      return '完整旗：灭（未齐套）';
    }

    function declarationText(bm) {
      if (!bm) return '—';
      const t = bm.total_fragments ?? 0;
      const r = bm.received_count ?? 0;
      const rej = bm.last_rejected;
      if (bm.violation === 'total_lt_received' && bm.declared_total != null) {
        return '权威 ' + t + ' · 已收 ' + r + ' · 被拒改口 ' + bm.declared_total;
      }
      if (rej && rej.code === 'total_lt_received') {
        return '权威 ' + t + ' · 已收 ' + r + ' · 最近被拒改口 ' + rej.declared_total;
      }
      return '总片数 ' + t + ' · 已收 ' + r;
    }

    function previewWarning(bm) {
      if (!bm) return '';
      const rej = bm.last_rejected;
      if (rej && rej.code === 'total_lt_received') {
        return '对方改口总片数 ' + rej.declared_total + ' 小于已收 ' + (rej.received_count ?? bm.received_count)
          + ' 片：声明已拒收，权威总片数仍为 ' + bm.total_fragments + '，完整旗熄灭，进度非满';
      }
      return bm.warning || '';
    }

    function cut05FaceRows(result) {
      if (!result || !result.three_surfaces) return [];
      const s = result.three_surfaces;
      return [
        { face: '总片数声明', state: s.total_declaration, ok: s.total_declaration.accepted === true || (result.path === 'A' && s.total_declaration.violation === 'total_lt_received'),
          text: '权威 ' + s.total_declaration.authoritative_total + ' / 被拒改口 ' + (s.total_declaration.declared_total ?? '—') + ' / 已收 ' + s.total_declaration.received_count },
        { face: '完整旗', state: s.complete_flag, ok: s.complete_flag.is_complete === false && Number(s.complete_flag.claimed_complete) === 0,
          text: 'is_complete=' + s.complete_flag.is_complete + ' claimed=' + s.complete_flag.claimed_complete },
        { face: '拼包预览进度', state: s.preview_progress, ok: s.preview_progress.progress_full === false && Number(s.preview_progress.progress_percent) < 100,
          text: s.preview_progress.received_parts + '/' + s.preview_progress.expected_total + ' = ' + s.preview_progress.progress_percent + '%（非满）' },
        { face: '正式报文册', state: s.formal_ledger, ok: Number(s.formal_ledger.count) === 0,
          text: '本会话正式标记 ' + s.formal_ledger.count + ' 条' },
      ];
    }

    async function runCut05Drill() {
      cut05.value.running = true;
      cut05.value.error = '';
      try {
        const res = await api('/api/cuts/cut05', {
          method: 'POST',
          body: JSON.stringify({ action: 'reproduce' }),
        });
        cut05.value.result = res;
        if (res.session_key) {
          cut05PollKey.value = res.session_key;
          previewKey.value = res.session_key;
          await loadPreview();
          await refreshFormal();
        }
      } catch (e) {
        cut05.value.error = e.message || 'cut05 演习失败';
      } finally {
        cut05.value.running = false;
      }
    }

    async function pollCut05Verdict() {
      const key = (cut05PollKey.value || '').trim()
        || (cut05.value.result && cut05.value.result.session_key)
        || previewKey.value;
      if (!key) {
        cut05.value.error = '请输入要轮询的会话键';
        return;
      }
      cut05.value.error = '';
      cut05PollKey.value = key;
      const t0 = performance.now();
      try {
        const v = await api('/api/cuts/cut05/verdict/' + encodeURIComponent(key));
        cut05Poll.value = v;
        cut05PollMs.value = Math.round((performance.now() - t0) * 100) / 100;
      } catch (e) {
        cut05.value.error = e.message || '轮询失败';
      }
    }

    async function loadPreview() {
      error.value = '';
      try {
        previewData.value = await api('/api/preview/' + encodeURIComponent(previewKey.value));
      } catch (e) {
        previewData.value = null;
        error.value = e.message || '预览加载失败';
      }
    }

    async function refreshAll() {
      if (!token.value) return;
      await Promise.all([
        refreshGateways(),
        refreshBurst(),
        refreshFormal(),
        refreshCold(),
        refreshAir(),
      ]);
    }

    async function submitBurst() {
      error.value = '';
      const text = burstForm.value.payload_text || '';
      const b64 = btoa(unescape(encodeURIComponent(text)));
      burstForm.value.payload_b64 = b64;
      const enc = new TextEncoder();
      const raw = enc.encode(text);
      const seqBytes = enc.encode(String(burstForm.value.seq_no));
      const buf = new Uint8Array(seqBytes.length + raw.length);
      buf.set(seqBytes, 0);
      buf.set(raw, seqBytes.length);
      const hash = await crypto.subtle.digest('SHA-256', buf);
      burstForm.value.checksum_hex = Array.from(new Uint8Array(hash))
        .map((b) => b.toString(16).padStart(2, '0')).join('');
      const body = { ...burstForm.value };
      delete body.payload_text;
      loading.value = true;
      try {
        const res = await api('/api/burst/ingest', { method: 'POST', body: JSON.stringify(body) });
        burstForm.value.seq_no += 1;
        if (res.promoted) await refreshFormal();
        await refreshBurst();
      } catch (e) {
        error.value = e.message;
      } finally {
        loading.value = false;
      }
    }

    const navItems = computed(() =>
      PAGE_META.filter((p) => p.id !== 'login' || !token.value)
    );

    watch(page, async (p) => {
      if (!token.value && p !== 'login') page.value = 'login';
      if (p === 'preview' && token.value) await loadPreview();
    });

    onMounted(async () => {
      if (token.value) {
        try {
          await refreshAll();
        } catch (e) {
          logout();
        }
      }
    });

    return {
      token, page, operator, error, loading, loginForm, gateways,
      recentFrags, openSessions, bitmapBoard, formalList, coldData, airRows,
      previewKey, previewData, burstForm, navItems,
      cut05, cut05PollKey, cut05Poll, cut05PollMs,
      doLogin, logout, submitBurst, refreshAll, loadPreview, PAGE_META,
      previewAssembledText, bitmapLabel, missingLabel,
      previewProgressPercent, previewBarClass, previewFlagText, declarationText, previewWarning,
      cut05FaceRows, runCut05Drill, pollCut05Verdict,
      fmtLatency_0, fmtLatency_1, fmtLatency_2,
    };
  },
  template: `
    <div>
      <header class="top-band" v-if="token">
        <div>
          <h1>FragRelay 应急 Mesh 网关</h1>
          <div class="sub">分片突发 · 位图齐套重装 · 非 TLV / 非 COBS</div>
        </div>
        <div>
          <span class="sub">{{ operator && operator.display_name }}</span>
          <button class="primary" style="margin-left:12px" @click="logout">退出</button>
        </div>
      </header>
      <nav class="nav-rail" v-if="token">
        <button v-for="p in PAGE_META.filter(x=>x.id!=='login')" :key="p.id"
          :class="{ active: page === p.id }" @click="page = p.id">{{ p.title }}</button>
        <button @click="refreshAll">刷新</button>
      </nav>
      <main class="main-stage">
        <p v-if="error" class="tag bad">{{ error }}</p>

        <section v-if="page === 'login'" class="card login-hero">
          <h2>Mesh 操作员登录</h2>
          <label>用户名</label>
          <input v-model="loginForm.username" autocomplete="username" />
          <label>口令</label>
          <input v-model="loginForm.password" type="password" autocomplete="current-password" />
          <button class="primary" :disabled="loading" @click="doLogin">进入控制台</button>
        </section>

        <section v-if="page === 'burst' && token" class="grid-2">
          <div class="card">
            <h2>突发片投喂</h2>
            <label>会话键</label>
            <input v-model="burstForm.session_key" />
            <label>网关</label>
            <select v-model="burstForm.gateway_code">
              <option v-for="g in gateways" :key="g.gateway_code" :value="g.gateway_code">
                {{ g.callsign }} ({{ g.gateway_code }})
              </option>
            </select>
            <label>协议版本</label>
            <input v-model="burstForm.version_tag" />
            <label>片序号 / 总片数</label>
            <div style="display:flex;gap:8px">
              <input type="number" v-model.number="burstForm.seq_no" />
              <input type="number" v-model.number="burstForm.total" />
            </div>
            <label>载荷明文</label>
            <textarea v-model="burstForm.payload_text" rows="3"></textarea>
            <button class="primary" :disabled="loading" @click="submitBurst">投喂本片</button>
          </div>
          <div class="card">
            <h2>最近入站片</h2>
            <div class="table-wrap">
              <table class="data">
                <thead><tr><th>会话</th><th>序</th><th>网关</th><th>字节</th></tr></thead>
                <tbody>
                  <tr v-for="f in recentFrags" :key="f.id">
                    <td>{{ f.session_key }}</td><td>{{ f.seq_no }}</td>
                    <td>{{ f.gateway_code }}</td><td>{{ f.payload_len }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </section>

        <section v-if="page === 'preview' && token">
          <div class="card">
            <h2>拼包预览</h2>
            <label>会话键</label>
            <input v-model="previewKey" />
            <button class="primary" @click="loadPreview">加载预览</button>
            <div v-if="previewData" style="margin-top:16px">
              <p class="face-line">
                <span class="face-name">总片数声明</span>
                <span class="tag" :class="(previewData.bitmap && previewData.bitmap.accepted_declaration === false) || (previewData.bitmap && previewData.bitmap.last_rejected) ? 'bad' : 'ok'">
                  {{ declarationText(previewData.bitmap) }}
                </span>
              </p>
              <p class="face-line">
                <span class="face-name">完整旗</span>
                <span class="tag" :class="(previewData.bitmap && previewData.bitmap.is_complete) ? 'ok' : ((previewData.bitmap && (previewData.bitmap.violation || previewData.bitmap.last_rejected)) ? 'bad' : 'warn')">
                  {{ previewFlagText(previewData.bitmap) }}
                </span>
                <span class="tag muted-tag">{{ bitmapLabel(previewData.bitmap) }}</span>
              </p>
              <div v-if="previewWarning(previewData.bitmap)" class="guard-warn">⚠ {{ previewWarning(previewData.bitmap) }}</div>
              <div class="progress-track" :class="previewBarClass(previewData.bitmap)">
                <div class="progress-fill" :class="previewBarClass(previewData.bitmap)"
                     :style="{ width: previewProgressPercent(previewData.bitmap) + '%' }"></div>
                <span class="progress-label">{{ previewProgressPercent(previewData.bitmap) }}%</span>
              </div>
              <p class="sub">拼包进度按权威锁定总片数计算并封顶 100%；改口总片数小于已收时进度不得画满。</p>
              <div class="bitmap-bar">{{ (previewData.bitmap && previewData.bitmap.mask_hex) || '—' }}</div>
              <div class="preview-box">{{ previewAssembledText(previewData) }}</div>
            </div>
          </div>

          <div class="card cut05-drill">
            <h2>刀05 验收演习 · 总片数小于已收（当班选定甲路径，不许改口）</h2>
            <p class="sub">复现链：先按较大总片数 <b>8</b> 收下 <b>6</b> 片（改口前完整旗灭）→ 对方把声明总片数改小为 <b>3</b>（小于已收 6）→ 守卫拒收改口、权威总片数不变、完整旗熄灭、正式报文册零增。三个假绿面与轮询判定同源。</p>
            <button class="primary" :disabled="cut05.running" @click="runCut05Drill">{{ cut05.running ? '复现判定中…' : '运行 cut05 复现演习' }}</button>
            <p v-if="cut05.error" class="tag bad" style="margin-top:10px;display:inline-block">{{ cut05.error }}</p>
            <div v-if="cut05.result" class="cut05-result" style="margin-top:14px">
              <p style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
                <span>会话键：<code>{{ cut05.result.session_key }}</code></span>
                <span class="tag" :class="cut05.result.ok ? 'ok' : 'bad'">{{ cut05.result.ok ? '全部不变量通过' : '存在未通过项' }}</span>
                <span class="tag" :class="cut05.result.latency.within_budget ? 'ok' : 'bad'">判定 {{ cut05.result.latency.decision_latency_ms }}ms / 预算 {{ cut05.result.latency.budget_ms }}ms</span>
                <span class="tag" :class="cut05.result.invariants.ingest_channel_rejected ? 'ok' : 'bad'">主写通道改口 {{ cut05.result.invariants.ingest_channel_rejected ? '已拒收' : '未拒收' }}</span>
              </p>
              <div class="table-wrap">
                <table class="data">
                  <thead><tr><th>假绿面</th><th>终态（同一 verdict 派生）</th><th>结论</th></tr></thead>
                  <tbody>
                    <tr v-for="row in cut05FaceRows(cut05.result)" :key="row.face">
                      <td>{{ row.face }}</td>
                      <td>{{ row.text }}</td>
                      <td><span class="tag" :class="row.ok ? 'ok' : 'bad'">{{ row.ok ? '同源一致·安全' : '仍假绿/不一致' }}</span></td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <div class="progress-track violation" style="margin-top:12px">
                <div class="progress-fill violation"
                     :style="{ width: (cut05.result.three_surfaces.preview_progress.progress_percent || 0) + '%' }"></div>
                <span class="progress-label">{{ cut05.result.three_surfaces.preview_progress.progress_percent }}% · 非满</span>
              </div>
              <p class="sub" style="margin-top:8px">{{ cut05.result.note }}</p>
            </div>
            <div style="margin-top:14px;display:flex;gap:8px;align-items:center;flex-wrap:wrap">
              <input v-model="cut05PollKey" placeholder="轮询会话键（默认取上次演习）" style="flex:1;min-width:220px" />
              <button class="primary" style="margin-top:0" @click="pollCut05Verdict">轮询判定</button>
            </div>
            <div v-if="cut05Poll" class="cut05-poll" style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap">
              <span class="tag" :class="cut05Poll.is_complete ? 'ok' : 'bad'">轮询完整旗：{{ cut05Poll.is_complete ? '亮' : '灭' }}</span>
              <span class="tag warn">权威总片数 {{ cut05Poll.authoritative_total }} · 已收 {{ cut05Poll.received_count }} · 进度 {{ cut05Poll.progress_percent }}%</span>
              <span class="tag" :class="cut05Poll.timing.within_budget ? 'ok' : 'bad'">HTTP 轮询往返 {{ cut05PollMs }}ms（判定 {{ cut05Poll.timing.decision_latency_ms }}ms）</span>
              <span v-if="cut05Poll.total_declaration.last_rejected" class="tag bad">最近拒收改口 {{ cut05Poll.total_declaration.last_rejected.declared_total }}（{{ cut05Poll.total_declaration.last_rejected.code }}）</span>
            </div>
          </div>

          <div class="card">
            <h2>开窗会话</h2>
            <table class="data">
              <thead><tr><th>会话</th><th>网关呼号</th><th>位图</th><th>进度</th><th>缺失</th></tr></thead>
              <tbody>
                <tr v-for="s in openSessions" :key="s.id">
                  <td>{{ s.session_key }}</td>
                  <td>{{ s.callsign }}</td>
                  <td>{{ bitmapLabel(s.bitmap) }}</td>
                  <td>
                    <div class="mini-track"><div class="mini-fill" :class="previewBarClass(s.bitmap)" :style="{ width: previewProgressPercent(s.bitmap) + '%' }"></div></div>
                    <span class="sub">{{ previewProgressPercent(s.bitmap) }}%</span>
                  </td>
                  <td>{{ missingLabel(s.bitmap) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section v-if="page === 'formal' && token" class="card">
          <h2>正式报文册</h2>
          <table class="data">
            <thead><tr><th>报文 UID</th><th>网关</th><th>字节</th><th>升册时间</th></tr></thead>
            <tbody>
              <tr v-for="m in formalList" :key="m.id">
                <td>{{ m.message_uid }}</td>
                <td>{{ m.callsign }}</td>
                <td>{{ m.body_bytes }}</td>
                <td>{{ m.promoted_at }}</td>
              </tr>
            </tbody>
          </table>
          <div v-for="m in formalList" :key="'b'+m.id" class="preview-box" style="margin-top:12px">
            {{ m.body_text }}
          </div>
        </section>

        <section v-if="page === 'cold' && token" class="card">
          <h2>残片冷库</h2>
          <p>存量 {{ coldData.summary.total }} 片</p>
          <table class="data">
            <thead><tr><th>会话</th><th>序</th><th>网关</th><th>原因</th></tr></thead>
            <tbody>
              <tr v-for="c in coldData.items" :key="c.id">
                <td>{{ c.session_key }}</td><td>{{ c.seq_no }}</td>
                <td>{{ c.gateway_code }}</td><td>{{ c.reason }}</td>
              </tr>
            </tbody>
          </table>
        </section>

        <section v-if="page === 'airperf' && token" class="card">
          <h2>空口时延板</h2>
          <table class="data">
            <thead><tr><th>网关</th><th>样本 ms</th><th>阈值</th><th>预算内</th></tr></thead>
            <tbody>
              <tr v-for="(a, idx) in airRows" :key="a.id">
                <td>{{ a.callsign }}</td>
                <td>{{ fmtLatency_0(a.sample_ms) }}</td>
                <td>{{ a.threshold_ms }}</td>
                <td><span :class="['tag', a.within_budget ? 'ok' : 'bad']">{{ a.within_budget ? '是' : '否' }}</span></td>
              </tr>
            </tbody>
          </table>
        </section>
      </main>
    </div>
  `,
}).mount('#app');
