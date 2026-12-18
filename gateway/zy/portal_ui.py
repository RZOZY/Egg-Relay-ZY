"""雲妈小锅饭 Community Portal UI (GGGateway Dashboard-inspired pale-teal minimalist design, 3-mode theme, SillyTavern-only guide)."""

from __future__ import annotations

from .ui_theme import (
    BRAND_CAT_HTML,
    FAVICON_LINK_HTML,
    SLEEPY_CAT_SVG,
    THEME_BOOT_SCRIPT,
    THEME_SHARED_CSS,
    THEME_SWITCHER_HTML,
    THEME_WIDGET_JS,
)

PORTAL_HTML = (
    r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>雲妈小锅饭</title>
__FAVICON_LINK_HTML__
__THEME_BOOT_SCRIPT__
<style>
__THEME_SHARED_CSS__

  .wrap { max-width: 900px; margin: 0 auto; padding: 22px 16px 64px; }
  header.topbar .brand-cat { width: 42px; height: 42px; border-radius: 13px; }
  header.topbar .cat-mark-svg { width: 38px; height: 38px; }
  header.topbar {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 12px; margin-bottom: 18px; padding-bottom: 14px; border-bottom: 1px solid var(--border);
  }
  .brand { display: flex; align-items: center; gap: 11px; min-width: 0; }
  .brand-title { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; }
  .brand h1 { margin: 0; font-size: 1.18rem; font-weight: 700; letter-spacing: -0.01em; }
  .top-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

  /* GGGateway Notice Banner */
  .notice {
    padding: 11px 14px; border-radius: 13px; margin-bottom: 12px; font-size: 0.85rem; line-height: 1.55;
    border: 1px solid var(--border); background: var(--surface); display: flex; align-items: center; gap: 10px;
  }
  .notice-err { background: var(--err-soft); border-color: rgba(214, 54, 56, 0.25); color: var(--err); }
  .notice-info { background: var(--primary-soft); border-color: var(--primary-border); color: var(--primary-ink); }

  /* GGGateway Dashboard Hero Endpoint Row */
  .endpoint-hero {
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  }
  .endpoint-click {
    flex: 1; min-width: 220px; cursor: pointer; padding: 4px 6px; margin: -4px -6px;
    border-radius: 10px; transition: background .14s ease;
  }
  .endpoint-click:hover { background: var(--surface-low); }
  .ep-label {
    font-size: 0.75rem; font-weight: 600; color: var(--muted);
    display: inline-flex; align-items: center; gap: 5px; margin-bottom: 3px;
  }
  .ep-label svg { width: 12.5px; height: 12.5px; stroke: currentColor; fill: none; stroke-width: 1.8; }
  .ep-url {
    font-size: 1.16rem; font-weight: 700; letter-spacing: -0.01em;
    word-break: break-all; line-height: 1.3;
  }
  .ep-url .ep-proto { color: var(--muted); font-weight: 500; }
  .ep-url .ep-path { color: var(--primary-ink); }

  /* Key & Copy Rows */
  .kv-row {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  }
  .code-bar {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    background: var(--surface-low); border: 1px solid var(--border);
    border-radius: 11px; padding: 9px 12px; font-size: 0.86rem; word-break: break-all;
  }
  .code-bar .code-txt { flex: 1; min-width: 0; font-weight: 500; }

  /* Native <details> Lookup Drawer */
  details.lookup-drawer { margin-top: 12px; padding-top: 11px; border-top: 1px solid var(--border); }
  details.lookup-drawer summary {
    cursor: pointer; list-style: none; font-size: 0.82rem; font-weight: 500; color: var(--muted);
    display: inline-flex; align-items: center; gap: 6px; user-select: none;
  }
  details.lookup-drawer summary::-webkit-details-marker { display: none; }
  details.lookup-drawer summary::before {
    content: "▸"; font-size: 0.78rem; color: var(--primary-ink); transition: transform .15s ease;
  }
  details.lookup-drawer[open] summary::before { transform: rotate(90deg); }
  details.lookup-drawer summary:hover { color: var(--text); }
  .lookup-body { margin-top: 10px; display: flex; gap: 8px; align-items: center; }

  /* Quota & Pool Cards Grid */
  .grid-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(205px, 1fr)); gap: 10px; }
  .stat-tile {
    background: var(--surface); border: 1px solid var(--border); border-radius: 14px;
    padding: 13px 15px; box-shadow: var(--shadow-card);
    display: flex; flex-direction: column; gap: 7px;
  }
  .stat-tile.recessed { background: var(--surface-low); box-shadow: none; }
  .stat-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .stat-name { font-size: 0.87rem; font-weight: 600; line-height: 1.3; }
  .bar-track { height: 5px; border-radius: 999px; background: var(--track); overflow: hidden; margin-top: 2px; }
  .bar-fill { height: 100%; border-radius: 999px; background: var(--primary); transition: width .28s ease; }

  /* GGGateway FunctionChoices Horizontal Segmented Selector */
  .choice-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 8px; margin-bottom: 14px; }
  .choice-btn {
    appearance: none; text-align: left; cursor: pointer;
    padding: 11px 13px; border-radius: 12px;
    background: var(--surface-low); color: var(--muted);
    border: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    transition: background .14s ease, border-color .14s ease, color .14s ease;
  }
  .choice-btn:hover { color: var(--text); border-color: var(--border-strong); }
  .choice-btn.active {
    background: var(--primary-soft); color: var(--primary-ink);
    border: 1.5px solid var(--primary);
  }
  .choice-btn .c-title { font-size: 0.86rem; font-weight: 600; display: block; }
  .choice-btn .c-sub { font-size: 0.75rem; opacity: 0.82; display: block; margin-top: 2px; }

  /* Clean 3-Step List */
  .step-list { list-style: none; padding: 0; margin: 12px 0 0; display: flex; flex-direction: column; gap: 9px; }
  .step-list li {
    display: flex; align-items: flex-start; gap: 10px; font-size: 0.87rem; line-height: 1.58; color: var(--text);
  }
  .step-num {
    width: 21px; height: 21px; border-radius: 6px;
    background: var(--primary-soft); color: var(--primary-ink);
    font-size: 0.75rem; font-weight: 700;
    display: inline-flex; align-items: center; justify-content: center;
    flex-shrink: 0; margin-top: 1px;
  }
  code.inline {
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 0.82em; padding: 1.5px 5px; border-radius: 5px;
    background: var(--surface-high); color: var(--primary-ink);
  }

  @media (max-width: 640px) {
    .wrap { padding: 16px 12px 48px; }
    .ep-url { font-size: 1.02rem; }
    .v-div { display: none; }
  }
</style>
</head>
<body>
<div class="wrap">
  <header class="topbar">
    <div class="brand">
      __BRAND_CAT_HTML__
      <div>
        <div class="brand-title">
          <h1 id="siteTitle">雲妈小锅饭</h1>
          <span class="dot-st dot-ok" id="serviceDot">运行中</span>
        </div>
        <div class="muted tnum" style="font-size:0.79rem;" id="resetCountdown">太平洋时间 00:00 自动刷新 · 计算中...</div>
      </div>
    </div>
    <div class="top-right">
      __THEME_SWITCHER_HTML__
      <div id="headerActions" style="display:inline-flex;align-items:center;gap:6px;"></div>
    </div>
  </header>

  <div id="errorBanner" class="notice notice-err hidden"></div>
  <div id="announcementBox" class="notice notice-info hidden"></div>

  <!-- 1. GGGateway Dashboard 核心总卡片 (Base URL + Key + Split Metrics) -->
  <section class="card">
    <div class="endpoint-hero">
      <div class="endpoint-click" onclick="copyText(document.getElementById('oaiBaseUrl').textContent, '已复制 OpenAI 兼容接口地址')" title="点击复制接口地址">
        <div class="ep-label">
          <svg viewBox="0 0 24 24"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
          <span>Base URL</span>
        </div>
        <div class="ep-url mono tnum" id="heroEndpointDisplay">--</div>
      </div>
      <button class="btn btn-tonal btn-sm" type="button" onclick="copyText(document.getElementById('oaiBaseUrl').textContent, '已复制 OpenAI Base URL')">复制地址</button>
    </div>

    <hr class="g-div" />

    <!-- 未登录：Discord 成员核验领取 -->
    <div id="loginCard">
      <div class="kv-row">
        <div style="flex:1; min-width:220px;">
          <div style="font-weight:600; font-size:0.93rem; margin-bottom:3px; display:flex; align-items:center; gap:6px;">
            <span>社区成员领取专属 Key</span>
            <span class="tip" tabindex="0" data-tip="仅使用 Discord OAuth2 核验你是否已加入目标社区服务器，无需读取私信或敏感权限；每日太平洋时间 00:00 自动重置额度。">?</span>
          </div>
          <div class="muted" id="guildHint">通过 Discord 验证服务器成员身份后即发专属 Key，太平洋时间 00:00 每日刷新。</div>
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap;">
          <a class="btn btn-primary" id="discordLoginBtn" href="/auth/discord/login">Discord 验证并领取</a>
          <a class="btn btn-ghost hidden" id="guildInviteBtn" href="#" target="_blank" rel="noopener">加入社区服务器</a>
        </div>
      </div>

      <details class="lookup-drawer">
        <summary>已有手工发放的 Key？查询今日剩余额度</summary>
        <div class="lookup-body">
          <input id="manualKeyInput" class="mono" placeholder="输入 sk-... 查询剩余次数" onkeydown="if(event.key==='Enter')lookupManualKey()" />
          <button class="btn btn-tonal" type="button" onclick="lookupManualKey()">查询</button>
        </div>
        <div id="manualKeyResult" style="margin-top:10px;"></div>
      </details>
    </div>

    <!-- 已登录：个人 API Key 行 -->
    <div id="userCard" class="hidden">
      <div class="kv-row" style="margin-bottom:8px;">
        <div>
          <div style="font-weight:600; font-size:0.92rem; display:flex; align-items:center; gap:6px;">
            <span>API Key</span>
            <span class="tip" tabindex="0" data-tip="请勿公开分享个人 Key。若怀疑泄露可点击「重置 Key」，旧 Key 立即失效且保留今日已用账本。小锅饭默认开启隐私隔离，不留存任何对话正文。">?</span>
          </div>
          <div class="muted tnum" id="userMeta"></div>
        </div>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
          <button class="btn btn-ghost btn-sm" type="button" onclick="toggleKeyMask()">显示 / 隐藏</button>
          <button class="btn btn-tonal btn-sm" type="button" onclick="copyText(STATE.rawKey, '已复制个人 API Key')">复制 Key</button>
          <button class="btn btn-danger btn-sm" type="button" onclick="rotateKey()">重置 Key</button>
        </div>
      </div>
      <div class="code-bar mono">
        <span class="code-txt" id="myKeyDisplay">sk-••••••••</span>
        <span class="badge b-primary">隐私隔离</span>
      </div>
    </div>

    <hr class="g-div" />

    <!-- GGGateway OverviewMetric 分栏指标栏 -->
    <div class="metric-split">
      <div class="metric-col">
        <div class="metric-lbl">可用模型桶</div>
        <div class="metric-val" id="heroBucketMetric">-- / --</div>
      </div>
      <div class="v-div"></div>
      <div class="metric-col">
        <div class="metric-lbl">号池平均余量</div>
        <div class="metric-val" style="color:var(--primary-ink);" id="heroPoolPct">--%</div>
      </div>
      <div class="v-div"></div>
      <div class="metric-col">
        <div class="metric-lbl">本周期重置倒计时</div>
        <div class="metric-val" id="heroCountdown">--:--:--</div>
      </div>
    </div>
  </section>

  <!-- 2. 登录后：我的今日剩余额度 -->
  <div id="myQuotaSection" class="hidden">
    <div class="sec-head">
      <span class="sec-title">我的今日额度</span>
      <span class="muted tnum" style="font-size:0.78rem;">仅 HTTP 200 成功响应计次</span>
    </div>
    <div class="grid-cards" id="myQuotaGrid"></div>
  </div>

  <!-- 3. 模型目录与余量状态 -->
  <div class="sec-head">
    <span class="sec-title">模型池状态</span>
    <span class="muted" style="font-size:0.78rem;">太平洋 00:00 刷新</span>
  </div>
  <div class="grid-cards" id="poolStatusGrid">
    <div class="stat-tile"><span class="muted">正在同步模型池...</span></div>
  </div>

  <!-- 4. SillyTavern（酒馆）专属接入指南 -->
  <div class="sec-head">
    <span class="sec-title">SillyTavern（酒馆）接入指南</span>
    <span class="muted" style="font-size:0.78rem;">3 步即连</span>
  </div>
  <section class="card">
    <div class="choice-row" role="tablist" aria-label="SillyTavern 连接模式">
      <button type="button" class="choice-btn active" id="tabOai" onclick="switchGuideTab('oai')">
        <div>
          <span class="c-title">OpenAI 兼容模式</span>
          <span class="c-sub">推荐 · 支持流式心跳防断连</span>
        </div>
        <span class="badge b-primary">推荐</span>
      </button>
      <button type="button" class="choice-btn" id="tabGem" onclick="switchGuideTab('gem')">
        <div>
          <span class="c-title">Google AI Studio 原生模式</span>
          <span class="c-sub">原生 v1beta 接口直通</span>
        </div>
        <span class="badge b-dim">原生</span>
      </button>
    </div>

    <div id="guideOai">
      <div class="muted" style="margin-bottom:6px; font-size:0.8rem;">自定义端点地址（Custom OpenAI-compatible URL）：</div>
      <div class="code-bar mono">
        <span class="code-txt" id="oaiBaseUrl"></span>
        <button class="btn btn-tonal btn-sm" type="button" onclick="copyText(document.getElementById('oaiBaseUrl').textContent, '已复制 OpenAI Base URL')">复制</button>
      </div>
      <ol class="step-list">
        <li><span class="step-num">1</span><span>打开 SillyTavern 顶部<b>插头图标（API 连接）</b>，API 类型选择 <b>对话补全（Chat Completion）</b>。</span></li>
        <li><span class="step-num">2</span><span>对话补全来源选择 <b>自定义（OpenAI 兼容 / Custom OpenAI-compatible）</b>。</span></li>
        <li><span class="step-num">3</span><span>将上方地址填入「自定义端点 / 代理 URL」，填入你的<b>专属 API Key</b>，点击<b>连接</b>后即可在模型列表中选择 <code class="inline">4C / 4N / 4H / 3.1-Pro / 3.8-Flash</code> 等模型。</span></li>
      </ol>
    </div>

    <div id="guideGem" class="hidden">
      <div class="muted" style="margin-bottom:6px; font-size:0.8rem;">Google AI Studio 反向代理地址（不含 <code class="inline">/v1</code>）：</div>
      <div class="code-bar mono">
        <span class="code-txt" id="gemBaseUrl"></span>
        <button class="btn btn-tonal btn-sm" type="button" onclick="copyText(document.getElementById('gemBaseUrl').textContent, '已复制 Gemini Base URL')">复制</button>
      </div>
      <ol class="step-list">
        <li><span class="step-num">1</span><span>打开 SillyTavern 顶部<b>插头图标（API 连接）</b>，API 类型选择 <b>对话补全（Chat Completion）</b>。</span></li>
        <li><span class="step-num">2</span><span>对话补全来源选择 <b>Google AI Studio</b>。</span></li>
        <li><span class="step-num">3</span><span>在反向代理 / 自定义 URL 中填入上方地址，填入你的<b>专属 API Key</b>，点击<b>连接</b>即可选择模型开聊。</span></li>
      </ol>
    </div>
  </section>
</div>

<div class="toast" id="toast"></div>
<div id="zyTipBox" role="tooltip"></div>

<script>
__THEME_WIDGET_JS__

const STATE = { rawKey: '', maskedKey: '', showKey: false, resetSec: 0, baseOrigin: window.location.origin };

function escHtml(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function showToast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.remove('show'), 2200);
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

function renderHeroEndpoint(origin) {
  const el = document.getElementById('heroEndpointDisplay');
  const m = String(origin || '').match(/^(https?:\/\/)(.+)$/i);
  if (!m) { el.textContent = origin + '/v1'; return; }
  el.innerHTML = `<span class="ep-proto">${escHtml(m[1])}</span><span>${escHtml(m[2])}</span><span class="ep-path">/v1</span>`;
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

function renderQuotaBoxes(containerId, snap, recessed = false) {
  const box = document.getElementById(containerId);
  if (!snap || !snap.buckets) { box.innerHTML = ''; return; }
  box.innerHTML = snap.buckets.map(b => {
    const limText = b.limit < 0 ? '不限' : b.limit;
    const remNum = b.remaining < 0 ? '∞' : b.remaining;
    const pct = b.limit <= 0 ? 0 : Math.min(100, Math.round((b.used / b.limit) * 100));
    const badgeCls = (b.remaining === 0) ? 'b-err' : (pct >= 80 ? 'b-warn' : 'b-primary');
    return `<div class="stat-tile${recessed ? ' recessed' : ''}">
      <div class="stat-top">
        <span class="stat-name">${escHtml(b.display_name || b.id)}</span>
        <span class="badge ${badgeCls}">${escHtml(remNum)} 剩</span>
      </div>
      <div class="muted tnum" style="font-size:0.8rem;">已用 ${escHtml(b.used)} / ${escHtml(limText)} 次</div>
      <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
    </div>`;
  }).join('');
}

async function rotateKey() {
  if (!confirm('确认重置你的专属 Key？旧 Key 会立即失效，今日已用次数不变。')) return;
  const r = await fetch('/api/portal/rotate-key', { method: 'POST' });
  const j = await r.json();
  if (!r.ok || !j.ok) return showToast(j.message || '重置失败');
  STATE.rawKey = j.key.key_value;
  STATE.maskedKey = j.key.key_preview;
  STATE.showKey = true;
  document.getElementById('myKeyDisplay').textContent = STATE.rawKey;
  showToast('已生成新 Key，请同步更新酒馆配置');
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
    out.innerHTML = `<div class="notice notice-err" style="margin:0;">${escHtml(j.message || '未找到该 Key')}</div>`;
    return;
  }
  out.innerHTML = `<div class="muted tnum" style="margin-bottom:8px;">Key：<b>${escHtml(j.name)}</b> · 状态：${escHtml(j.quota.status)} · 限速：${escHtml(j.quota.rpm_limit)}/分</div><div class="grid-cards" id="manualQGrid"></div>`;
  renderQuotaBoxes('manualQGrid', j.quota, true);
}

function syncCountdownText() {
  const cd = fmtCountdown(STATE.resetSec);
  document.getElementById('resetCountdown').textContent = `太平洋 00:00 自动刷新 · 剩余 ${cd}`;
  const hc = document.getElementById('heroCountdown');
  if (hc) hc.textContent = cd;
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
      `使用 Discord 登录自动核验「${stRes.discord_guild_name}」成员身份，通过后即发专属 Key，太平洋时间 00:00 每日重置。`;
  }
  if (stRes.discord_guild_invite_url) {
    const inv = document.getElementById('guildInviteBtn');
    inv.href = stRes.discord_guild_invite_url;
    inv.classList.remove('hidden');
  }
  if (stRes.public_base_url) STATE.baseOrigin = stRes.public_base_url.replace(/\/+$/, '');
  document.getElementById('oaiBaseUrl').textContent = `${STATE.baseOrigin}/v1`;
  document.getElementById('gemBaseUrl').textContent = STATE.baseOrigin;
  renderHeroEndpoint(STATE.baseOrigin);

  STATE.resetSec = Number(stRes.seconds_until_reset || 0);
  syncCountdownText();

  const grid = document.getElementById('poolStatusGrid');
  const poolModels = stRes.buckets || [];
  const okCount = poolModels.filter(m => m.health !== 'cooldown').length;
  document.getElementById('heroBucketMetric').textContent = `${okCount} / ${poolModels.length}`;
  const pctValues = poolModels.map(m => m.pool_remaining_pct).filter(v => v != null).map(Number);
  document.getElementById('heroPoolPct').textContent = pctValues.length
    ? Math.round(pctValues.reduce((a, b) => a + b, 0) / pctValues.length) + '%'
    : '--%';

  if (poolModels.length) {
    grid.innerHTML = poolModels.map(m => {
      const dotCls = m.health === 'ok' ? 'dot-ok' : (m.health === 'busy' ? 'dot-warn' : 'dot-err');
      const label = m.health === 'ok' ? '正常' : (m.health === 'busy' ? '紧张' : '冷却中');
      const pct = m.pool_remaining_pct == null ? 100 : Math.max(0, Math.min(100, Number(m.pool_remaining_pct)));
      return `<div class="stat-tile">
        <div class="stat-top">
          <span class="stat-name">${escHtml(m.display_name)}</span>
          <span class="dot-st ${dotCls}">${label}</span>
        </div>
        <div class="muted tnum" style="font-size:0.79rem;">每日默认 ${escHtml(m.default_daily_limit)} 次 · 池余量 ${m.pool_remaining_pct ?? '--'}%</div>
        <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
      </div>`;
    }).join('');
  } else {
    grid.innerHTML = `<div class="card" style="grid-column: 1 / -1;"><div class="empty-state"><div class="empty-cat-pad">__SLEEPY_CAT_SVG__</div><div class="empty-title">雲妈打盹备锅中</div><div class="empty-sub">暂无可用模型池数据，稍后刷新再来看看。</div></div></div>`;
  }

  const hdr = document.getElementById('headerActions');
  if (meRes.logged_in && meRes.user && meRes.key) {
    document.getElementById('loginCard').classList.add('hidden');
    document.getElementById('userCard').classList.remove('hidden');
    document.getElementById('myQuotaSection').classList.remove('hidden');
    STATE.rawKey = meRes.key.key_value;
    STATE.maskedKey = meRes.key.key_preview;
    document.getElementById('myKeyDisplay').textContent = STATE.maskedKey;
    const uname = meRes.user.global_name || meRes.user.username;
    document.getElementById('userMeta').textContent =
      `${uname} · 档位 ${meRes.quota.tier_name} · 限速 ${meRes.quota.rpm_limit} 次/分`;
    renderQuotaBoxes('myQuotaGrid', meRes.quota);
    hdr.innerHTML = `<span class="badge b-primary">${escHtml(uname)}</span>
      <form method="post" action="/auth/discord/logout" style="display:inline;"><button class="btn btn-ghost btn-sm" type="submit">退出</button></form>`;
  } else {
    hdr.innerHTML = `<a class="btn btn-tonal btn-sm" href="/auth/discord/login">Discord 登录</a>`;
  }
}

setInterval(() => {
  if (STATE.resetSec > 0) STATE.resetSec -= 1;
  syncCountdownText();
}, 1000);

loadPortal();
</script>
</body>
</html>
"""
    .replace("__FAVICON_LINK_HTML__", FAVICON_LINK_HTML)
    .replace("__BRAND_CAT_HTML__", BRAND_CAT_HTML)
    .replace("__SLEEPY_CAT_SVG__", SLEEPY_CAT_SVG)
    .replace("__THEME_BOOT_SCRIPT__", THEME_BOOT_SCRIPT)
    .replace("__THEME_SHARED_CSS__", THEME_SHARED_CSS)
    .replace("__THEME_SWITCHER_HTML__", THEME_SWITCHER_HTML)
    .replace("__THEME_WIDGET_JS__", THEME_WIDGET_JS)
)
