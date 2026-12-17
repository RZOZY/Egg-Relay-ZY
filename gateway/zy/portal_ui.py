"""Community Charity Portal HTML UI (Discord login, PT quota view, SillyTavern-only setup guide)."""

from __future__ import annotations

PORTAL_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Egg-Relay-ZY 公益发鸡蛋站</title>
<style>
  :root {
    --bg: #0f172a;
    --card: #1e293b;
    --card-2: #162032;
    --border: rgba(148, 163, 184, 0.18);
    --text: #f1f5f9;
    --muted: #94a3b8;
    --accent: #f59e0b;
    --accent-2: #38bdf8;
    --green: #22c55e;
    --red: #ef4444;
    --discord: #5865F2;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif;
    background: radial-gradient(circle at top right, #1e293b, #0b1120 60%);
    color: var(--text); min-height: 100vh; line-height: 1.6;
  }
  .wrap { max-width: 960px; margin: 0 auto; padding: 24px 16px 64px; }
  header {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 12px; margin-bottom: 24px; padding-bottom: 16px; border-bottom: 1px solid var(--border);
  }
  .brand { display: flex; align-items: center; gap: 10px; }
  .brand h1 { margin: 0; font-size: 1.35rem; font-weight: 700; }
  .pill {
    display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px;
    border-radius: 999px; font-size: 0.82rem; background: rgba(245, 158, 11, 0.15); color: #fcd34d;
    border: 1px solid rgba(245, 158, 11, 0.35);
  }
  .card {
    background: var(--card); border: 1px solid var(--border); border-radius: 14px;
    padding: 20px; margin-bottom: 18px; box-shadow: 0 10px 30px rgba(0,0,0,0.22);
  }
  .card h2 { margin: 0 0 12px; font-size: 1.08rem; display: flex; align-items: center; gap: 8px; }
  .muted { color: var(--muted); font-size: 0.9rem; }
  .btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 8px;
    border: none; border-radius: 10px; padding: 10px 16px; font-size: 0.92rem; font-weight: 600;
    cursor: pointer; transition: transform .12s, opacity .12s; color: #fff; text-decoration: none;
  }
  .btn:hover { opacity: 0.92; transform: translateY(-1px); }
  .btn-discord { background: var(--discord); }
  .btn-primary { background: linear-gradient(135deg, #f59e0b, #ea580c); }
  .btn-ghost { background: rgba(148,163,184,0.14); color: var(--text); border: 1px solid var(--border); }
  .btn-danger { background: rgba(239,68,68,0.18); color: #fca5a5; border: 1px solid rgba(239,68,68,0.4); }
  .btn-sm { padding: 6px 12px; font-size: 0.82rem; border-radius: 8px; }
  .grid-3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }
  .stat-box {
    background: var(--card-2); border: 1px solid var(--border); border-radius: 12px; padding: 14px;
  }
  .stat-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
  .dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
  .dot-green { background: var(--green); box-shadow: 0 0 8px var(--green); }
  .dot-amber { background: var(--accent); box-shadow: 0 0 8px var(--accent); }
  .dot-red { background: var(--red); box-shadow: 0 0 8px var(--red); }
  .bar-bg { height: 8px; border-radius: 999px; background: rgba(148,163,184,0.18); overflow: hidden; margin-top: 8px; }
  .bar-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #38bdf8, #f59e0b); transition: width .3s; }
  .code-row {
    display: flex; align-items: center; gap: 8px; background: #0b1120;
    border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px; margin: 8px 0;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.88rem;
    word-break: break-all;
  }
  .code-row span { flex: 1; }
  .tabs { display: flex; gap: 8px; margin-bottom: 14px; flex-wrap: wrap; }
  .tab {
    padding: 8px 14px; border-radius: 9px; cursor: pointer; font-size: 0.88rem; font-weight: 600;
    background: rgba(148,163,184,0.1); color: var(--muted); border: 1px solid transparent;
  }
  .tab.active { background: rgba(56,189,248,0.15); color: #7dd3fc; border-color: rgba(56,189,248,0.4); }
  .steps { padding-left: 20px; margin: 8px 0; }
  .steps li { margin-bottom: 8px; }
  .alert {
    padding: 12px 14px; border-radius: 10px; margin-bottom: 14px; font-size: 0.9rem;
    background: rgba(239,68,68,0.14); border: 1px solid rgba(239,68,68,0.35); color: #fecaca;
  }
  .alert-info {
    background: rgba(56,189,248,0.12); border-color: rgba(56,189,248,0.3); color: #bae6fd;
  }
  .hidden { display: none !important; }
  .toast {
    position: fixed; right: 20px; bottom: 20px; background: #1e293b; color: #f8fafc;
    border: 1px solid var(--accent); padding: 10px 16px; border-radius: 10px;
    box-shadow: 0 8px 24px rgba(0,0,0,0.35); opacity: 0; pointer-events: none; transition: opacity .2s;
  }
  .toast.show { opacity: 1; }
  input.text-in {
    background: #0b1120; border: 1px solid var(--border); color: var(--text);
    border-radius: 9px; padding: 9px 12px; font-size: 0.9rem; width: 100%;
  }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="brand">
      <span style="font-size:1.6rem;">🥚</span>
      <div>
        <h1 id="siteTitle">Egg-Relay-ZY 公益发鸡蛋站</h1>
        <div class="muted" id="resetCountdown">太平洋时间 00:00 自动刷新额度 · 计算中...</div>
      </div>
    </div>
    <div id="headerActions"></div>
  </header>

  <div id="errorBanner" class="alert hidden"></div>
  <div id="announcementBox" class="alert alert-info hidden"></div>

  <!-- 1. 公益站实时脱敏状态 -->
  <section class="card">
    <h2>📡 公益鸡蛋池实时状态</h2>
    <div class="grid-3" id="poolStatusGrid">
      <div class="stat-box"><span class="muted">加载池状态中...</span></div>
    </div>
  </section>

  <!-- 2. 登录前：Discord 领取卡片 -->
  <section class="card" id="loginCard">
    <h2>🎁 社区成员领取专属鸡蛋 Key</h2>
    <p class="muted" id="guildHint">
      使用你的 Discord 账号登录，系统将自动核验是否已加入指定社区服务器（无需任何私密权限）。通过后立即发放你的专属公益 Key，每日太平洋时间 00:00 自动刷新。
    </p>
    <div style="display:flex; gap:10px; flex-wrap:wrap; margin-top:14px;">
      <a class="btn btn-discord" id="discordLoginBtn" href="/auth/discord/login">
        使用 Discord 登录并领取鸡蛋
      </a>
      <a class="btn btn-ghost hidden" id="guildInviteBtn" href="#" target="_blank" rel="noopener">
        还没进群？先加入社区服务器
      </a>
    </div>
    <hr style="border:none; border-top:1px solid var(--border); margin:18px 0;" />
    <div class="muted" style="margin-bottom:8px;">已有管理员手工发放的 Key？直接输入查询今日剩余额度：</div>
    <div style="display:flex; gap:8px;">
      <input class="text-in" id="manualKeyInput" placeholder="输入 sk-... 查询额度" />
      <button class="btn btn-ghost" onclick="lookupManualKey()">查询</button>
    </div>
    <div id="manualKeyResult" style="margin-top:12px;"></div>
  </section>

  <!-- 3. 登录后：个人鸡蛋 Key 与配额卡片 -->
  <section class="card hidden" id="userCard">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:12px;">
      <div>
        <h2 style="margin:0;">🔑 我的公益鸡蛋 Key</h2>
        <div class="muted" id="userMeta"></div>
      </div>
      <div style="display:flex; gap:8px;">
        <button class="btn btn-ghost btn-sm" onclick="toggleKeyMask()">显示/隐藏</button>
        <button class="btn btn-danger btn-sm" onclick="rotateKey()">重置 Key</button>
      </div>
    </div>

    <div class="code-row">
      <span id="myKeyDisplay">sk-****</span>
      <button class="btn btn-primary btn-sm" onclick="copyText(STATE.rawKey, '已复制个人 API Key')">复制 Key</button>
    </div>
    <div class="muted" style="font-size:0.82rem;">
      ⚠️ 请勿公开分享你的个人 Key；若怀疑泄露可随时点击「重置 Key」（旧 Key 立即失效，今日已用次数保留）。隐私声明：本站默认<b>不保存</b>你的任何对话内容。
    </div>

    <h2 style="margin-top:18px;">📊 今日剩余鸡蛋额度</h2>
    <div class="grid-3" id="myQuotaGrid"></div>
  </section>

  <!-- 4. SillyTavern（酒馆）专属小白接入指南 -->
  <section class="card">
    <h2>🍺 SillyTavern（酒馆）专属接入指南</h2>
    <p class="muted" style="margin-top:0;">
      下方已自动填入本站最新接口地址与你的个人 Key，任选一种连接方式照着填 3 步即可开聊（推荐使用 <b>OpenAI 兼容模式</b>，支持心跳防断连）：
    </p>
    <div class="tabs">
      <button class="tab active" id="tabOai" onclick="switchGuideTab('oai')">方式一：OpenAI 兼容模式（推荐）</button>
      <button class="tab" id="tabGem" onclick="switchGuideTab('gem')">方式二：Google AI Studio 原生模式</button>
    </div>

    <div id="guideOai">
      <div class="muted">酒馆 API 地址（Custom OpenAI-compatible Reverse Proxy URL）：</div>
      <div class="code-row">
        <span id="oaiBaseUrl"></span>
        <button class="btn btn-ghost btn-sm" onclick="copyText(document.getElementById('oaiBaseUrl').textContent, '已复制 OpenAI Base URL')">复制地址</button>
      </div>
      <ol class="steps">
        <li>打开 SillyTavern → 顶部插头图标（API 连接）→ API 类型选择 <b>对话补全（Chat Completion）</b>。</li>
        <li>对话补全来源选择 <b>自定义（OpenAI 兼容 / Custom OpenAI-compatible）</b>。</li>
        <li>将上面的 <b>API 地址</b> 填入「自定义端点 / 代理 URL」，把你的 <b>个人鸡蛋 Key</b> 填入「API 密钥」，点击 <b>连接</b> 后在模型下拉框选择 4C / 4N / 4H 对应模型即可！</li>
      </ol>
    </div>

    <div id="guideGem" class="hidden">
      <div class="muted">酒馆 Google AI Studio 代理地址（Base URL）：</div>
      <div class="code-row">
        <span id="gemBaseUrl"></span>
        <button class="btn btn-ghost btn-sm" onclick="copyText(document.getElementById('gemBaseUrl').textContent, '已复制 Gemini Base URL')">复制地址</button>
      </div>
      <ol class="steps">
        <li>打开 SillyTavern → 顶部插头图标（API 连接）→ API 类型选择 <b>对话补全（Chat Completion）</b>。</li>
        <li>对话补全来源选择 <b>Google AI Studio</b>。</li>
        <li>在反向代理 / 自定义 URL 中填入上方地址（不含 <code>/v1</code>），填入你的 <b>个人鸡蛋 Key</b>，点击 <b>连接</b> 即可选择模型使用。</li>
      </ol>
    </div>
  </section>
</div>
<div class="toast" id="toast"></div>

<script>
const STATE = { rawKey: '', maskedKey: '', showKey: false, resetSec: 0, baseOrigin: window.location.origin };

function showToast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.add('show');
  setTimeout(() => el.classList.remove('show'), 2200);
}

async function copyText(txt, msg) {
  if (!txt) return showToast('请先登录领取 Key');
  try { await navigator.clipboard.writeText(txt); showToast(msg || '已复制'); }
  catch { showToast('复制失败，请手动选中复制'); }
}

function fmtCountdown(sec) {
  sec = Math.max(0, Math.floor(sec));
  const h = String(Math.floor(sec / 3600)).padStart(2, '0');
  const m = String(Math.floor((sec % 3600) / 60)).padStart(2, '0');
  const s = String(sec % 60).padStart(2, '0');
  return `${h}:${m}:${s}`;
}

function switchGuideTab(tab) {
  document.getElementById('tabOai').classList.toggle('active', tab === 'oai');
  document.getElementById('tabGem').classList.toggle('active', tab === 'gem');
  document.getElementById('guideOai').classList.toggle('hidden', tab !== 'oai');
  document.getElementById('guideGem').classList.toggle('hidden', tab !== 'gem');
}

function toggleKeyMask() {
  STATE.showKey = !STATE.showKey;
  document.getElementById('myKeyDisplay').textContent = STATE.showKey ? STATE.rawKey : STATE.maskedKey;
}

function renderQuotaBoxes(containerId, snap) {
  const box = document.getElementById(containerId);
  if (!snap || !snap.buckets) { box.innerHTML = ''; return; }
  box.innerHTML = snap.buckets.map(b => {
    const limText = b.limit < 0 ? '不限' : b.limit;
    const pct = b.limit <= 0 ? 0 : Math.min(100, Math.round((b.used / b.limit) * 100));
    return `<div class="stat-box">
      <div class="stat-top"><b>${b.display_name || b.id}</b><span class="pill">${b.remaining < 0 ? '∞' : b.remaining} 剩</span></div>
      <div class="muted">今日已用 ${b.used} / ${limText} 次</div>
      <div class="bar-bg"><div class="bar-fill" style="width:${pct}%"></div></div>
    </div>`;
  }).join('');
}

async function rotateKey() {
  if (!confirm('确认重置你的公益 Key？旧 Key 会立即失效，今日已用次数不变。')) return;
  const r = await fetch('/api/portal/rotate-key', { method: 'POST' });
  const j = await r.json();
  if (!r.ok || !j.ok) return showToast(j.message || '重置失败');
  STATE.rawKey = j.key.key_value;
  STATE.maskedKey = j.key.key_preview;
  STATE.showKey = true;
  document.getElementById('myKeyDisplay').textContent = STATE.rawKey;
  showToast('已生成全新 Key，请同步更新酒馆配置！');
}

async function lookupManualKey() {
  const k = document.getElementById('manualKeyInput').value.trim();
  if (!k) return;
  const r = await fetch('/api/portal/lookup-key', {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ key: k })
  });
  const j = await r.json();
  const out = document.getElementById('manualKeyResult');
  if (!r.ok || !j.ok) {
    out.innerHTML = `<div class="alert">${j.message || '未找到该 Key'}</div>`;
    return;
  }
  out.innerHTML = `<div class="muted" style="margin-bottom:8px;">Key：<b>${j.name}</b> · 状态：${j.quota.status} · RPM 上限：${j.quota.rpm_limit}/分</div><div class="grid-3" id="manualQGrid"></div>`;
  renderQuotaBoxes('manualQGrid', j.quota);
}

async function loadPortal() {
  const urlParams = new URLSearchParams(window.location.search);
  const err = urlParams.get('error');
  if (err) {
    const eb = document.getElementById('errorBanner');
    eb.textContent = err;
    eb.classList.remove('hidden');
  }

  const [stRes, meRes] = await Promise.all([
    fetch('/api/portal/status').then(r => r.json()).catch(() => ({})),
    fetch('/api/portal/me').then(r => r.json()).catch(() => ({ logged_in: false })),
  ]);

  if (stRes.site_title) {
    document.getElementById('siteTitle').textContent = stRes.site_title;
    document.title = stRes.site_title;
  }
  if (stRes.site_announcement) {
    const ab = document.getElementById('announcementBox');
    ab.textContent = stRes.site_announcement;
    ab.classList.remove('hidden');
  }
  if (stRes.discord_guild_name) {
    document.getElementById('guildHint').textContent =
      `使用 Discord 账号登录，系统将自动核验你是否已加入「${stRes.discord_guild_name}」。通过后立即发放专属鸡蛋 Key，每日太平洋时间 00:00 自动刷新。`;
  }
  if (stRes.discord_guild_invite_url) {
    const inv = document.getElementById('guildInviteBtn');
    inv.href = stRes.discord_guild_invite_url;
    inv.classList.remove('hidden');
  }
  if (stRes.public_base_url) STATE.baseOrigin = stRes.public_base_url.replace(/\/+$/, '');
  document.getElementById('oaiBaseUrl').textContent = `${STATE.baseOrigin}/v1`;
  document.getElementById('gemBaseUrl').textContent = STATE.baseOrigin;

  STATE.resetSec = Number(stRes.seconds_until_reset || 0);
  const grid = document.getElementById('poolStatusGrid');
  const poolModels = stRes.buckets || [];
  if (poolModels.length) {
    grid.innerHTML = poolModels.map(m => {
      const dotCls = m.health === 'ok' ? 'dot-green' : (m.health === 'busy' ? 'dot-amber' : 'dot-red');
      const label = m.health === 'ok' ? '运行正常' : (m.health === 'busy' ? '排队/紧张' : '冷却中');
      return `<div class="stat-box">
        <div class="stat-top"><b>${m.display_name}</b><span><i class="dot ${dotCls}"></i> ${label}</span></div>
        <div class="muted">默认每日配额：${m.default_daily_limit} 次 · 池可用率 ${m.pool_remaining_pct ?? '--'}%</div>
      </div>`;
    }).join('');
  } else {
    grid.innerHTML = '<div class="stat-box"><span class="muted">暂无可用池数据</span></div>';
  }

  const hdr = document.getElementById('headerActions');
  if (meRes.logged_in && meRes.user && meRes.key) {
    document.getElementById('loginCard').classList.add('hidden');
    document.getElementById('userCard').classList.remove('hidden');
    STATE.rawKey = meRes.key.key_value;
    STATE.maskedKey = meRes.key.key_preview;
    document.getElementById('myKeyDisplay').textContent = STATE.maskedKey;
    document.getElementById('userMeta').textContent =
      `Discord: ${meRes.user.global_name || meRes.user.username} · 档位: ${meRes.quota.tier_name} · 限速: ${meRes.quota.rpm_limit} 次/分`;
    renderQuotaBoxes('myQuotaGrid', meRes.quota);
    hdr.innerHTML = `<span class="pill">👤 ${meRes.user.global_name || meRes.user.username}</span>
      <form method="post" action="/auth/discord/logout" style="display:inline;"><button class="btn btn-ghost btn-sm" type="submit">退出</button></form>`;
  } else {
    hdr.innerHTML = `<a class="btn btn-discord btn-sm" href="/auth/discord/login">Discord 登录</a>`;
  }
}

setInterval(() => {
  if (STATE.resetSec > 0) STATE.resetSec -= 1;
  document.getElementById('resetCountdown').textContent =
    `太平洋时间 00:00 自动刷新 · 距离下次放蛋：${fmtCountdown(STATE.resetSec)}`;
}, 1000);

loadPortal();
</script>
</body>
</html>
"""
