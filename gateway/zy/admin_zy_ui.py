"""Unified Egg-Relay-ZY Admin Console HTML UI (VPS Monitor, Account Matrix, Discord/Keys, Mihomo, Upstream, Migration)."""

from __future__ import annotations

ADMIN_ZY_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Egg-Relay-ZY 统一管理控制台</title>
<style>
  :root {
    --bg: #0b1120; --side: #111827; --card: #1e293b; --card2: #162032;
    --border: rgba(148,163,184,0.18); --text: #f1f5f9; --muted: #94a3b8;
    --accent: #f59e0b; --blue: #38bdf8; --green: #22c55e; --red: #ef4444;
  }
  * { box-sizing: border-box; }
  body { margin:0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif;
    background: var(--bg); color: var(--text); display: flex; min-height: 100vh; font-size: 14px; }
  nav.sidebar {
    width: 230px; flex-shrink: 0; background: var(--side); border-right: 1px solid var(--border);
    padding: 18px 12px; display: flex; flex-direction: column; gap: 6px;
  }
  .logo { font-size: 1.08rem; font-weight: 700; padding: 6px 10px 14px; border-bottom: 1px solid var(--border); margin-bottom: 6px; }
  .nav-btn {
    text-align: left; background: transparent; border: 1px solid transparent; color: var(--muted);
    padding: 10px 12px; border-radius: 10px; cursor: pointer; font-size: 0.92rem; font-weight: 500;
  }
  .nav-btn:hover { background: rgba(148,163,184,0.08); color: var(--text); }
  .nav-btn.active { background: rgba(245,158,11,0.14); color: #fcd34d; border-color: rgba(245,158,11,0.32); }
  main { flex: 1; padding: 22px 24px; overflow-x: auto; max-width: 1400px; }
  .panel { display: none; }
  .panel.active { display: block; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px; margin-bottom: 16px; }
  .card h3 { margin: 0 0 12px; font-size: 1rem; display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .grid-4 { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; margin-bottom: 14px; }
  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 14px; }
  .kpi { background: var(--card2); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; }
  .kpi .lbl { color: var(--muted); font-size: 0.82rem; }
  .kpi .val { font-size: 1.35rem; font-weight: 700; margin-top: 4px; }
  .muted { color: var(--muted); font-size: 0.85rem; }
  .btn {
    border: none; border-radius: 8px; padding: 7px 13px; cursor: pointer; font-weight: 600; font-size: 0.85rem;
    color: #fff; background: #2563eb; display: inline-flex; align-items: center; gap: 6px;
  }
  .btn:hover { opacity: 0.9; }
  .btn-amber { background: linear-gradient(135deg, #f59e0b, #d97706); }
  .btn-ghost { background: rgba(148,163,184,0.14); color: var(--text); border: 1px solid var(--border); }
  .btn-red { background: rgba(239,68,68,0.2); color: #fca5a5; border: 1px solid rgba(239,68,68,0.4); }
  .btn-green { background: rgba(34,197,94,0.2); color: #86efac; border: 1px solid rgba(34,197,94,0.4); }
  .btn-sm { padding: 4px 9px; font-size: 0.78rem; }
  input, select, textarea {
    background: #0b1120; border: 1px solid var(--border); color: var(--text);
    border-radius: 8px; padding: 7px 10px; font-size: 0.86rem; width: 100%;
  }
  table { width: 100%; border-collapse: collapse; font-size: 0.84rem; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); vertical-align: middle; }
  th { color: var(--muted); font-weight: 600; }
  .badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.75rem; font-weight: 600; }
  .b-ok { background: rgba(34,197,94,0.18); color: #86efac; }
  .b-warn { background: rgba(245,158,11,0.18); color: #fcd34d; }
  .b-err { background: rgba(239,68,68,0.18); color: #fca5a5; }
  .b-info { background: rgba(56,189,248,0.18); color: #7dd3fc; }
  .row-flex { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  pre.logbox {
    background: #050914; border: 1px solid var(--border); border-radius: 10px; padding: 12px;
    max-height: 360px; overflow: auto; font-size: 0.78rem; color: #cbd5e1; white-space: pre-wrap;
  }
  iframe.upframe { width: 100%; height: calc(100vh - 95px); border: 1px solid var(--border); border-radius: 12px; background: #fff; }
  .toast {
    position: fixed; right: 20px; bottom: 20px; background: #1e293b; border: 1px solid var(--accent);
    padding: 10px 16px; border-radius: 10px; opacity: 0; pointer-events: none; transition: opacity .2s; z-index: 99;
  }
  .toast.show { opacity: 1; }
  @media (max-width: 820px) {
    body { flex-direction: column; }
    nav.sidebar { width: 100%; flex-direction: row; overflow-x: auto; border-right: none; border-bottom: 1px solid var(--border); }
    .logo { display: none; }
  }
</style>
</head>
<body>
<nav class="sidebar">
  <div class="logo">🥚 Egg-Relay-ZY 控制台</div>
  <button class="nav-btn active" onclick="showTab('overview', this)">📊 概览 & VPS 监控</button>
  <button class="nav-btn" onclick="showTab('keys', this)">🔑 Discord & 分 Key 管控</button>
  <button class="nav-btn" onclick="showTab('mihomo', this)">🌐 Mihomo 500G 出口</button>
  <button class="nav-btn" onclick="showTab('upstream', this)">🤖 上游 Google 账号池</button>
  <button class="nav-btn" onclick="showTab('logs', this)">📜 隐私调用日志</button>
  <button class="nav-btn" onclick="showTab('settings', this)">⚙️ Discord 与站点配置</button>
  <button class="nav-btn" onclick="showTab('ops', this)">🧳 一键迁机 & 服务日志</button>
  <div style="margin-top:auto; padding-top:12px; border-top:1px solid var(--border); display:flex; flex-direction:column; gap:6px;">
    <a class="nav-btn" href="/portal" target="_blank" style="text-decoration:none;">🔗 打开群友门户</a>
    <a class="nav-btn" href="/admin-legacy" target="_blank" style="text-decoration:none;">🧩 旧版控制台</a>
    <button class="nav-btn" onclick="logoutAdmin()">🚪 退出登录</button>
  </div>
</nav>

<main>
  <!-- TAB 1: OVERVIEW + VPS MONITOR + ACCOUNT MATRIX -->
  <section id="tab-overview" class="panel active">
    <div class="grid-4" id="vpsKpis"></div>
    <div class="card">
      <h3>🩺 四大核心组件健康状态 <button class="btn btn-ghost btn-sm" onclick="loadOverview()">刷新</button></h3>
      <div class="grid-4" id="svcHealth"></div>
    </div>
    <div class="card">
      <h3>
        <span>⚖️ 账号 × 模型 额度均衡矩阵（Anti-Skew）</span>
        <div class="row-flex">
          <select id="rotatorStrategySel" style="width:auto;">
            <option value="quota_balanced">比例均衡 quota_balanced（推荐）</option>
            <option value="per_model_round_robin">分模型严格轮询 per_model_round_robin</option>
            <option value="least_used">当日已用最少 least_used</option>
            <option value="sticky">粘性优先 sticky</option>
          </select>
          <button class="btn btn-amber btn-sm" onclick="saveStrategy()">切换调度策略</button>
        </div>
      </h3>
      <div class="muted" style="margin-bottom:10px;">
        默认采用 <b>quota_balanced</b>：按每个账号在对应模型（4C / 4N / 4H）上的剩余额度比例均衡派发，防止单账号单模型被先吃空。
      </div>
      <div style="overflow-x:auto;"><table id="matrixTable"></table></div>
    </div>
  </section>

  <!-- TAB 2: DISCORD USERS, BUCKETS & MANUAL KEYS -->
  <section id="tab-keys" class="panel">
    <div class="card">
      <h3>🥚 模型配额桶默认值（PT 00:00 每日刷新） <button class="btn btn-ghost btn-sm" onclick="loadKeysTab()">刷新</button></h3>
      <div class="grid-4" id="bucketsBox"></div>
      <div class="row-flex" style="margin-top:8px;">
        <input id="newBucketId" placeholder="桶 ID (如 4C)" style="width:120px;" />
        <input id="newBucketName" placeholder="显示名 (如 4C Carbon)" style="width:180px;" />
        <input id="newBucketPatterns" placeholder="匹配关键词逗号分隔 (如 carbon,4c)" style="width:240px;" />
        <input id="newBucketLimit" type="number" placeholder="默认日额" value="25" style="width:110px;" />
        <button class="btn btn-amber btn-sm" onclick="saveBucket()">新增 / 更新模型桶</button>
      </div>
    </div>

    <div class="card">
      <h3>➕ 签发手工独立 Key（免 Discord 登录，支持 JiQi 全套限控）</h3>
      <div class="row-flex">
        <input id="mkName" placeholder="备注名 (如 亲友A)" style="width:150px;" />
        <input id="mk4C" type="number" placeholder="4C日额" value="25" style="width:90px;" />
        <input id="mk4N" type="number" placeholder="4N日额" value="25" style="width:90px;" />
        <input id="mk4H" type="number" placeholder="4H日额" value="25" style="width:90px;" />
        <input id="mkRpm" type="number" placeholder="RPM/分" value="10" style="width:90px;" />
        <input id="mkTotal" type="number" placeholder="总次(-1不限)" value="-1" style="width:110px;" />
        <select id="mkExpHours" style="width:120px;">
          <option value="">永久有效</option>
          <option value="24">1 天</option>
          <option value="168">7 天</option>
          <option value="720">30 天</option>
        </select>
        <input id="mkModels" placeholder="允许模型/桶 (留空全部)" style="width:170px;" />
        <button class="btn btn-amber btn-sm" onclick="createManualKey()">创建 Key</button>
      </div>
    </div>

    <div class="card">
      <h3>👥 Discord 社区领蛋成员（支持单人覆写额度/限速/封禁）</h3>
      <div style="overflow-x:auto;"><table id="dcUsersTable"></table></div>
    </div>

    <div class="card">
      <h3>🗝️ 全站 API Key 列表（含隐私开关与启停）</h3>
      <div style="overflow-x:auto;"><table id="allKeysTable"></table></div>
    </div>
  </section>

  <!-- TAB 3: MIHOMO 500G CLASH SUBSCRIPTION -->
  <section id="tab-mihomo" class="panel">
    <div class="card">
      <h3>🌐 500G 机场 Clash / Mihomo YAML 订阅导入（仅 127.0.0.1 本机出站，合规不对外开放）</h3>
      <div class="row-flex">
        <input id="mihomoSubUrl" placeholder="粘贴你的 Clash / Mihomo YAML 订阅链接（https://...）" style="flex:1;" />
        <button class="btn btn-amber" onclick="importMihomoSub()">拉取并热重载</button>
        <button class="btn btn-ghost" onclick="testMihomoDelays()">⚡ 对 Google AI Studio 测速</button>
        <button class="btn btn-ghost" onclick="loadMihomoTab()">刷新</button>
      </div>
      <div class="muted" id="mihomoStatusLine" style="margin-top:10px;"></div>
    </div>
    <div class="card">
      <h3>📍 可用出口节点（点选即刻生效）</h3>
      <div style="overflow-x:auto;"><table id="mihomoNodesTable"></table></div>
    </div>
  </section>

  <!-- TAB 4: EMBEDDED UPSTREAM AISTUDIO-API -->
  <section id="tab-upstream" class="panel">
    <iframe class="upframe" id="upstreamIframe" src="about:blank"></iframe>
  </section>

  <!-- TAB 5: PRIVACY LOGS -->
  <section id="tab-logs" class="panel">
    <div class="card">
      <h3>
        <span>📜 调用日志（默认隐私隔离：不落盘群友对话正文）</span>
        <div class="row-flex">
          <input id="logSearch" placeholder="按 Key 名 / 模型 / 报错搜索..." style="width:220px;" />
          <button class="btn btn-ghost btn-sm" onclick="loadLogsTab()">搜索 / 刷新</button>
        </div>
      </h3>
      <div style="overflow-x:auto;"><table id="logsTable"></table></div>
    </div>
  </section>

  <!-- TAB 6: DISCORD OAUTH & SITE SETTINGS -->
  <section id="tab-settings" class="panel">
    <div class="card">
      <h3>⚙️ Discord 服务器核验与公益门户设置</h3>
      <div class="grid-2" id="settingsForm">
        <div><label class="muted">站点名称</label><input id="set_site_title" /></div>
        <div><label class="muted">公网域名 Base URL（如 https://egg.yourdomain.me，留空自动用当前访问域名）</label><input id="set_public_base_url" /></div>
        <div><label class="muted">Discord Application Client ID</label><input id="set_discord_client_id" /></div>
        <div><label class="muted">Discord Application Client Secret（留空不改）</label><input id="set_discord_client_secret" type="password" placeholder="留空保持当前已保存密钥" /></div>
        <div><label class="muted">允许领取的目标 Discord 服务器 Guild ID（多个用逗号分隔，如类脑服务器 ID）</label><input id="set_discord_allowed_guild_ids" /></div>
        <div><label class="muted">目标服务器展示名称</label><input id="set_discord_guild_name" /></div>
        <div><label class="muted">Discord 回调地址 Redirect URI（留空自动拼 当前域名/auth/discord/callback）</label><input id="set_discord_redirect_uri" /></div>
        <div><label class="muted">社区服务器邀请链接（选填，门户展示）</label><input id="set_discord_guild_invite_url" /></div>
        <div>
          <label class="muted">Discord 核验模式（已预留 Bot 身份组分档接口）</label>
          <select id="set_discord_auth_mode">
            <option value="oauth_guild">纯 OAuth2 服务器成员核验（无需拉 Bot，推荐）</option>
            <option value="bot_role">Bot 身份组（Role）分档核验（预留扩展）</option>
          </select>
        </div>
        <div>
          <label class="muted">全局隐私正文留存总开关（建议保持关闭 0）</label>
          <select id="set_global_save_payload">
            <option value="0">0 — 关闭（严格隐私隔离，绝不保存聊天正文）</option>
            <option value="1">1 — 允许（仅对单独开启的 Key 保存正文）</option>
          </select>
        </div>
      </div>
      <div style="margin-top:12px;">
        <label class="muted">门户顶部公告</label>
        <textarea id="set_site_announcement" rows="2"></textarea>
      </div>
      <div style="margin-top:14px;">
        <button class="btn btn-amber" onclick="saveSettings()">保存全部设置</button>
      </div>
    </div>
  </section>

  <!-- TAB 7: PAINLESS MIGRATION & LOG VIEWER -->
  <section id="tab-ops" class="panel">
    <div class="card">
      <h3>🧳 一键无痛迁机（Altare → GitHub 教育包 DigitalOcean / Azure）</h3>
      <p class="muted">
        导出包包含：SQLite 联机热备份（所有 Discord 用户、Key、配额、配置）、Google 账号 Cookie 与轮换状态、Mihomo 本地订阅配置。新 VPS 部署好后导入此包 + 使用同一个 Cloudflare Tunnel Token，<b>全站域名和群友 Key 零变化无缝切换！</b>
      </p>
      <div class="row-flex">
        <a class="btn btn-amber" href="/__zy/admin/backup/export" style="text-decoration:none;">⬇️ 一键导出迁移包 (.tar.gz)</a>
        <input type="file" id="migFileInput" accept=".tar.gz,.tgz" style="width:260px;" />
        <button class="btn btn-green" onclick="importMigration()">⬆️ 上传导入迁移包</button>
      </div>
    </div>
    <div class="card">
      <h3>
        <span>📄 实时组件运行日志</span>
        <div class="row-flex">
          <select id="logCompSel" style="width:150px;" onchange="loadCompLog()">
            <option value="gateway">gateway</option>
            <option value="aistudio">aistudio-api</option>
            <option value="mihomo">mihomo</option>
            <option value="cloudflared">cloudflared</option>
          </select>
          <button class="btn btn-ghost btn-sm" onclick="loadCompLog()">刷新日志</button>
          <button class="btn btn-red btn-sm" onclick="restartComp()">重启该服务 (systemd)</button>
        </div>
      </h3>
      <pre class="logbox" id="compLogBox">加载中...</pre>
    </div>
  </section>
</main>
<div class="toast" id="toast"></div>

<script>
let CSRF = '';
async function api(url, opts = {}) {
  opts.headers = Object.assign({}, opts.headers || {});
  if (CSRF) opts.headers['X-CSRF-Token'] = CSRF;
  const r = await fetch(url, opts);
  const ct = r.headers.get('content-type') || '';
  const data = ct.includes('application/json') ? await r.json() : await r.text();
  if (!r.ok) throw new Error((data && (data.detail || data.message || data.error)) || `HTTP ${r.status}`);
  return data;
}
function toast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg; el.classList.add('show');
  setTimeout(() => el.classList.remove('show'), 2400);
}
function showTab(name, btn) {
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  if (btn) btn.classList.add('active');
  if (name === 'overview') loadOverview();
  if (name === 'keys') loadKeysTab();
  if (name === 'mihomo') loadMihomoTab();
  if (name === 'upstream') {
    const f = document.getElementById('upstreamIframe');
    if (f.src === 'about:blank') f.src = '/upstream/';
  }
  if (name === 'logs') loadLogsTab();
  if (name === 'settings') loadSettingsTab();
  if (name === 'ops') loadCompLog();
}
async function initCsrf() {
  try {
    const info = await fetch('/__gateway/health').then(r => r.json());
    if (info && info.csrf) CSRF = info.csrf;
  } catch {}
  try {
    const z = await fetch('/__zy/admin/csrf').then(r => r.json());
    if (z && z.csrf) CSRF = z.csrf;
  } catch {}
}
async function logoutAdmin() {
  await api('/__gateway/logout', { method: 'POST' });
  window.location.href = '/login';
}

async function loadOverview() {
  try {
    const d = await api('/__zy/admin/overview');
    const v = d.vps || {};
    const s = d.summary || {};
    document.getElementById('vpsKpis').innerHTML = `
      <div class="kpi"><div class="lbl">CPU / 核心</div><div class="val">${v.cpu_percent}% <span class="muted">(${v.cpu_cores}核)</span></div></div>
      <div class="kpi"><div class="lbl">内存占用</div><div class="val">${v.mem_used_mb} / ${v.mem_total_mb} MB <span class="muted">(${v.mem_percent}%)</span></div></div>
      <div class="kpi"><div class="lbl">硬盘占用</div><div class="val">${v.disk_used_gb} / ${v.disk_total_gb} GB <span class="muted">(${v.disk_percent}%)</span></div></div>
      <div class="kpi"><div class="lbl">实时网速 (↓ / ↑)</div><div class="val">${v.net_rx_kbps} / ${v.net_tx_kbps} <span class="muted">KB/s</span></div></div>
      <div class="kpi"><div class="lbl">Discord 社区成员</div><div class="val">${s.discord_users_total || 0}</div></div>
      <div class="kpi"><div class="lbl">活跃 API Key</div><div class="val">${s.keys_active || 0} / ${s.keys_total || 0}</div></div>
      <div class="kpi"><div class="lbl">今日成功调用 (PT ${s.pt_date || ''})</div><div class="val">${s.today_success || 0}</div></div>
      <div class="kpi"><div class="lbl">今日异常次数</div><div class="val">${s.today_errors || 0}</div></div>
    `;
    const svcs = d.services || {};
    document.getElementById('svcHealth').innerHTML = Object.entries(svcs).map(([k, info]) => `
      <div class="kpi">
        <div class="lbl">${k}</div>
        <div style="margin-top:6px;"><span class="badge ${info.online ? 'b-ok' : 'b-err'}">${info.online ? '在线' : '离线'}</span>
        <span class="muted" style="margin-left:6px;">${info.detail || ''}</span></div>
      </div>
    `).join('');

    const mat = d.matrix;
    const tbl = document.getElementById('matrixTable');
    if (!mat || !mat.accounts) {
      tbl.innerHTML = '<tr><td class="muted">未连接到上游 aistudio-api 或暂无账号（请先在「上游 Google 账号池」导入 Pro/Ultra 账号）。</td></tr>';
      return;
    }
    if (mat.strategy) document.getElementById('rotatorStrategySel').value = mat.strategy;
    const models = mat.models || [];
    let html = '<thead><tr><th>账号</th><th>档位</th><th>状态</th>' + models.map(m => `<th>${m}</th>`).join('') + '</tr></thead><tbody>';
    for (const acc of mat.accounts) {
      const stBadge = acc.session_expired ? '<span class="badge b-err">Cookie失效</span>' :
                      (!acc.enabled ? '<span class="badge b-warn">已停用</span>' : '<span class="badge b-ok">正常</span>');
      html += `<tr><td><b>${acc.name}</b></td><td><span class="badge b-info">${acc.tier}</span></td><td>${stBadge}</td>`;
      for (const m of models) {
        const c = (acc.models || {})[m] || {};
        const cls = !c.available ? 'b-err' : (c.remaining_pct < 25 ? 'b-warn' : 'b-ok');
        const txt = c.cooldown_remaining > 0 ? `冷却 ${c.cooldown_remaining}s` : `${c.used || 0}/${c.limit || 0} (${c.remaining_pct ?? 100}%)`;
        html += `<td><span class="badge ${cls}">${txt}</span></td>`;
      }
      html += '</tr>';
    }
    html += '</tbody>';
    tbl.innerHTML = html;
  } catch (e) { toast('加载概览失败: ' + e.message); }
}

async function saveStrategy() {
  const strategy = document.getElementById('rotatorStrategySel').value;
  try {
    await api('/__zy/admin/rotator/strategy', {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ strategy })
    });
    toast('已切换上游调度策略为 ' + strategy);
    loadOverview();
  } catch (e) { toast('切换失败: ' + e.message); }
}

async function loadKeysTab() {
  try {
    const d = await api('/__zy/admin/keys-overview');
    document.getElementById('bucketsBox').innerHTML = (d.buckets || []).map(b => `
      <div class="kpi">
        <div class="lbl">${b.display_name} (${b.id})</div>
        <div class="val">${b.default_daily_limit} <span class="muted">次/天</span></div>
        <div class="muted">匹配: ${(b.match_patterns || []).join(', ')}</div>
      </div>
    `).join('');

    const uRows = (d.discord_users || []).map(u => {
      const tu = u.today_usage || {};
      const uText = Object.entries(tu).filter(([k]) => k !== '__total__').map(([k,v]) => `${k}:${v}`).join(' ') || '0';
      return `<tr>
        <td><b>${u.global_name || u.username}</b><div class="muted">${u.discord_id}</div></td>
        <td><span class="badge b-info">${u.tier_id}</span></td>
        <td>${uText}</td>
        <td>${u.custom_rpm_limit ?? '默认'}</td>
        <td>${u.is_banned ? '<span class="badge b-err">已封禁</span>' : '<span class="badge b-ok">正常</span>'}</td>
        <td class="row-flex">
          <button class="btn btn-ghost btn-sm" onclick="editUserQuota('${u.discord_id}')">调额度/RPM</button>
          <button class="btn ${u.is_banned ? 'btn-green' : 'btn-red'} btn-sm" onclick="toggleBan('${u.discord_id}', ${!u.is_banned})">${u.is_banned ? '解封' : '封禁'}</button>
        </td>
      </tr>`;
    }).join('');
    document.getElementById('dcUsersTable').innerHTML =
      '<thead><tr><th>Discord 用户</th><th>档位</th><th>今日已用</th><th>RPM</th><th>状态</th><th>操作</th></tr></thead><tbody>' +
      (uRows || '<tr><td colspan="6" class="muted">暂无 Discord 领取记录</td></tr>') + '</tbody>';

    const kRows = (d.keys || []).map(k => {
      const stCls = k.status_label === 'active' ? 'b-ok' : (k.status_label === 'disabled' ? 'b-warn' : 'b-err');
      return `<tr>
        <td><b>${k.name}</b><div class="muted">${k.owner_type} · ${k.key_preview}</div></td>
        <td><span class="badge ${stCls}">${k.status_label}</span></td>
        <td>${k.total_used} / ${k.total_limit < 0 ? '∞' : k.total_limit}</td>
        <td>${k.save_payload ? '<span class="badge b-warn">存正文</span>' : '<span class="badge b-ok">隐私隔离</span>'}</td>
        <td class="row-flex">
          <button class="btn btn-ghost btn-sm" onclick="navigator.clipboard.writeText('${k.key_value}');toast('已复制 Key')">复制</button>
          <button class="btn btn-ghost btn-sm" onclick="toggleKeyField(${k.id}, 'enabled', ${!k.enabled})">${k.enabled ? '停用' : '启用'}</button>
          <button class="btn btn-ghost btn-sm" onclick="toggleKeyField(${k.id}, 'save_payload', ${!k.save_payload})">切隐私</button>
          <button class="btn btn-red btn-sm" onclick="deleteKey(${k.id})">删除</button>
        </td>
      </tr>`;
    }).join('');
    document.getElementById('allKeysTable').innerHTML =
      '<thead><tr><th>Key 备注</th><th>状态</th><th>累计用量</th><th>隐私</th><th>操作</th></tr></thead><tbody>' +
      (kRows || '<tr><td colspan="5" class="muted">暂无 API Key</td></tr>') + '</tbody>';
  } catch (e) { toast('加载 Key 列表失败: ' + e.message); }
}

async function saveBucket() {
  const id = document.getElementById('newBucketId').value.trim();
  const display_name = document.getElementById('newBucketName').value.trim() || id;
  const patterns = document.getElementById('newBucketPatterns').value.split(',').map(s => s.trim()).filter(Boolean);
  const limit = Number(document.getElementById('newBucketLimit').value || 25);
  if (!id) return toast('请输入桶 ID');
  try {
    await api('/__zy/admin/buckets', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ id, display_name, match_patterns: patterns, default_daily_limit: limit })
    });
    toast('已保存模型桶 ' + id);
    loadKeysTab();
  } catch (e) { toast(e.message); }
}

async function createManualKey() {
  const expH = document.getElementById('mkExpHours').value;
  const models = document.getElementById('mkModels').value.split(',').map(s => s.trim()).filter(Boolean);
  const body = {
    name: document.getElementById('mkName').value.trim() || 'friend',
    bucket_limits_override: {
      '4C': Number(document.getElementById('mk4C').value || 25),
      '4N': Number(document.getElementById('mk4N').value || 25),
      '4H': Number(document.getElementById('mk4H').value || 25),
    },
    rpm_override: Number(document.getElementById('mkRpm').value || 10),
    total_limit: Number(document.getElementById('mkTotal').value || -1),
    expires_in_hours: expH ? Number(expH) : null,
    allowed_models: models,
  };
  try {
    const r = await api('/__zy/admin/keys', {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(body)
    });
    await navigator.clipboard.writeText(r.key.key_value).catch(() => {});
    toast('已创建并复制新 Key: ' + r.key.key_preview);
    loadKeysTab();
  } catch (e) { toast(e.message); }
}

async function toggleKeyField(id, field, val) {
  try {
    await api(`/__zy/admin/keys/${id}`, {
      method: 'PATCH', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ [field]: val })
    });
    loadKeysTab();
  } catch (e) { toast(e.message); }
}
async function deleteKey(id) {
  if (!confirm('确认删除该 Key？')) return;
  try { await api(`/__zy/admin/keys/${id}`, { method: 'DELETE' }); loadKeysTab(); }
  catch (e) { toast(e.message); }
}
async function toggleBan(did, ban) {
  try {
    await api(`/__zy/admin/discord-users/${did}`, {
      method: 'PATCH', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ is_banned: ban })
    });
    loadKeysTab();
  } catch (e) { toast(e.message); }
}
async function editUserQuota(did) {
  const c4 = prompt('输入自定义 4C 每日额度（留空取消）：', '25');
  if (c4 === null) return;
  const n4 = prompt('输入自定义 4N 每日额度：', '25');
  const h4 = prompt('输入自定义 4H 每日额度：', '25');
  const rpm = prompt('输入自定义每分钟 RPM 上限：', '10');
  try {
    await api(`/__zy/admin/discord-users/${did}`, {
      method: 'PATCH', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({
        custom_bucket_limits: {'4C': Number(c4), '4N': Number(n4), '4H': Number(h4)},
        custom_rpm_limit: Number(rpm),
      })
    });
    toast('已更新该用户配额与限速');
    loadKeysTab();
  } catch (e) { toast(e.message); }
}

async function loadMihomoTab() {
  try {
    const d = await api('/__zy/admin/mihomo/status');
    document.getElementById('mihomoStatusLine').innerHTML =
      `状态：<b>${d.reachable ? '在线' : '未连接 (' + d.error + ')'}</b> · 本机代理：<code>${d.proxy_url}</code> · 当前选中：<b>${d.active_node || '-'}</b>` +
      (d.auto_resolved_node ? ` (自动测速当前: ${d.auto_resolved_node})` : '');
    const rows = (d.nodes || []).map(n => `<tr>
      <td><b>${n.name}</b> ${n.selected ? '<span class="badge b-ok">当前使用</span>' : ''}</td>
      <td>${n.type}</td>
      <td>${n.delay_ms > 0 ? n.delay_ms + ' ms' : (n.delay_ms < 0 ? '超时' : '--')}</td>
      <td><button class="btn btn-ghost btn-sm" onclick="selectNode(${JSON.stringify(n.name)})">切到此节点</button></td>
    </tr>`).join('');
    document.getElementById('mihomoNodesTable').innerHTML =
      '<thead><tr><th>节点名称</th><th>类型</th><th>Google 延迟</th><th>操作</th></tr></thead><tbody>' +
      (rows || '<tr><td colspan="4" class="muted">暂无节点，请先在上方粘贴 500G Clash YAML 订阅链接并拉取。</td></tr>') + '</tbody>';
  } catch (e) { toast(e.message); }
}
async function importMihomoSub() {
  const url = document.getElementById('mihomoSubUrl').value.trim();
  if (!url) return toast('请先粘贴 Clash YAML 订阅链接');
  try {
    const r = await api('/__zy/admin/mihomo/subscribe', {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ url })
    });
    toast(`导入成功（${r.node_count} 个节点）：${r.reload_message}`);
    loadMihomoTab();
  } catch (e) { toast('导入失败: ' + e.message); }
}
async function selectNode(name) {
  try {
    const r = await api('/__zy/admin/mihomo/select', {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ name })
    });
    toast(r.message || '已切换');
    loadMihomoTab();
  } catch (e) { toast(e.message); }
}
async function testMihomoDelays() {
  toast('正在对 Google AI Studio 测速，请稍等几秒...');
  try {
    await api('/__zy/admin/mihomo/test-delay', { method: 'POST' });
    toast('测速完成！');
    loadMihomoTab();
  } catch (e) { toast(e.message); }
}

async function loadLogsTab() {
  const q = encodeURIComponent(document.getElementById('logSearch').value.trim());
  try {
    const d = await api(`/__zy/admin/logs?limit=120&search=${q}`);
    const rows = (d.items || []).map(l => `<tr>
      <td>${new Date(l.ts * 1000).toLocaleString()}</td>
      <td><b>${l.key_name}</b></td>
      <td><span class="badge b-info">${l.protocol}</span> ${l.model} <span class="badge b-warn">${l.bucket_id}</span></td>
      <td><span class="badge ${l.status_code === 200 ? 'b-ok' : 'b-err'}">${l.status_code}</span></td>
      <td>${Math.round(l.duration_ms)} ms</td>
      <td>${l.total_tokens || 0}</td>
      <td class="muted">${l.error_message || (l.has_payload ? '[已留存报文]' : '[隐私不留正文]')}</td>
    </tr>`).join('');
    document.getElementById('logsTable').innerHTML =
      '<thead><tr><th>时间</th><th>Key</th><th>协议 / 模型 / 桶</th><th>状态</th><th>耗时</th><th>Tokens</th><th>说明</th></tr></thead><tbody>' +
      (rows || '<tr><td colspan="7" class="muted">暂无日志</td></tr>') + '</tbody>';
  } catch (e) { toast(e.message); }
}

async function loadSettingsTab() {
  try {
    const s = await api('/__zy/admin/settings');
    for (const k of [
      'site_title', 'public_base_url', 'discord_client_id', 'discord_allowed_guild_ids',
      'discord_guild_name', 'discord_redirect_uri', 'discord_guild_invite_url',
      'discord_auth_mode', 'global_save_payload', 'site_announcement'
    ]) {
      const el = document.getElementById('set_' + k);
      if (el && s[k] !== undefined) el.value = s[k];
    }
  } catch (e) { toast(e.message); }
}
async function saveSettings() {
  const payload = {};
  for (const k of [
    'site_title', 'public_base_url', 'discord_client_id', 'discord_allowed_guild_ids',
    'discord_guild_name', 'discord_redirect_uri', 'discord_guild_invite_url',
    'discord_auth_mode', 'global_save_payload', 'site_announcement'
  ]) {
    payload[k] = document.getElementById('set_' + k).value;
  }
  const sec = document.getElementById('set_discord_client_secret').value.trim();
  if (sec) payload.discord_client_secret = sec;
  try {
    await api('/__zy/admin/settings', {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload)
    });
    toast('设置已保存！');
    document.getElementById('set_discord_client_secret').value = '';
  } catch (e) { toast(e.message); }
}

async function loadCompLog() {
  const c = document.getElementById('logCompSel').value;
  try {
    const r = await api(`/__zy/admin/ops/logs?component=${c}`);
    document.getElementById('compLogBox').textContent = r.content || '';
  } catch (e) { toast(e.message); }
}
async function restartComp() {
  const c = document.getElementById('logCompSel').value;
  if (!confirm(`确认重启 ${c} 服务？`)) return;
  try {
    const r = await api('/__zy/admin/ops/restart', {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ component: c })
    });
    toast(r.message);
  } catch (e) { toast(e.message); }
}
async function importMigration() {
  const fi = document.getElementById('migFileInput');
  if (!fi.files || !fi.files[0]) return toast('请先选择迁移 .tar.gz 文件');
  if (!confirm('导入迁移包将覆盖当前数据库与账号 Cookie，确认继续？')) return;
  const fd = new FormData();
  fd.append('file', fi.files[0]);
  try {
    const r = await api('/__zy/admin/backup/import', { method: 'POST', body: fd });
    toast(`迁移包导入成功（恢复 ${r.extracted_files} 个文件），建议刷新页面！`);
  } catch (e) { toast('导入失败: ' + e.message); }
}

initCsrf().then(loadOverview);
</script>
</body>
</html>
"""
