"""Egg-Relay-ZY Unified Admin Console UI v2.

Design principles:
- Strict 2-zone sidebar separation:
  1) 日常管理（傻瓜向导式操作区：Google账号池 / 群友与分Key / 模型与订阅规则 / 500G出口）
  2) 监控与运维（纯数据流隔离区：VPS与号池双维度热力矩阵 / 隐私日志 / 站点配置 / 迁机与日志）
- All verbose explanations are collapsed into interactive `?` hover/click tooltips (`.tip`).
- Native in-page modals replace browser `prompt()` dialogs.
"""

from __future__ import annotations

ADMIN_ZY_HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Egg-Relay-ZY 控制台</title>
<style>
  :root {
    --bg: #0b1120; --side: #0f172a; --card: #162033; --card2: #111a2c;
    --border: rgba(148,163,184,0.16); --text: #f1f5f9; --muted: #94a3b8;
    --accent: #f59e0b; --blue: #38bdf8; --green: #22c55e; --red: #ef4444; --purple: #a78bfa;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif;
    background: var(--bg); color: var(--text); display: flex; min-height: 100vh; font-size: 14px;
  }
  /* Sidebar */
  nav.sidebar {
    width: 236px; flex-shrink: 0; background: var(--side); border-right: 1px solid var(--border);
    padding: 18px 12px; display: flex; flex-direction: column; gap: 4px;
  }
  .logo {
    font-size: 1.05rem; font-weight: 700; padding: 6px 10px 14px;
    border-bottom: 1px solid var(--border); margin-bottom: 8px;
    display: flex; align-items: center; gap: 8px;
  }
  .nav-group {
    font-size: 0.72rem; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase;
    color: #64748b; padding: 10px 10px 4px;
  }
  .nav-btn {
    text-align: left; background: transparent; border: 1px solid transparent; color: var(--muted);
    padding: 9px 12px; border-radius: 9px; cursor: pointer; font-size: 0.9rem; font-weight: 500;
    display: flex; align-items: center; gap: 8px; transition: all .14s; text-decoration: none;
  }
  .nav-btn:hover { background: rgba(148,163,184,0.08); color: var(--text); }
  .nav-btn.active { background: rgba(245,158,11,0.14); color: #fcd34d; border-color: rgba(245,158,11,0.3); }

  /* Main */
  main { flex: 1; padding: 24px 28px; overflow-x: auto; max-width: 1460px; }
  .panel { display: none; }
  .panel.active { display: block; }
  .page-head {
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;
    gap: 12px; margin-bottom: 18px;
  }
  .page-head h2 { margin: 0; font-size: 1.2rem; display: flex; align-items: center; gap: 8px; }
  .card {
    background: var(--card); border: 1px solid var(--border); border-radius: 13px;
    padding: 18px 20px; margin-bottom: 16px;
  }
  .card h3 {
    margin: 0 0 14px; font-size: 0.98rem; font-weight: 600;
    display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
  }
  .h-title { display: inline-flex; align-items: center; gap: 6px; }
  .grid-4 { display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 12px; margin-bottom: 14px; }
  .grid-3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 12px; }
  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; }
  .kpi { background: var(--card2); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; }
  .kpi .lbl { color: var(--muted); font-size: 0.8rem; display: flex; align-items: center; gap: 5px; }
  .kpi .val { font-size: 1.3rem; font-weight: 700; margin-top: 4px; }
  .muted { color: var(--muted); font-size: 0.84rem; }

  /* Interactive ? Tooltip (rendered via fixed body portal #zyTipBox — never clipped by viewport or overflow) */
  .tip {
    position: relative; display: inline-flex; align-items: center; justify-content: center;
    width: 17px; height: 17px; border-radius: 50%; font-size: 11px; font-weight: 700;
    color: var(--muted); border: 1px solid rgba(148,163,184,0.38); background: rgba(148,163,184,0.08);
    cursor: help; flex-shrink: 0; user-select: none;
  }
  .tip:hover, .tip:focus { color: #fcd34d; border-color: var(--accent); outline: none; }
  #zyTipBox {
    position: fixed; left: -9999px; top: -9999px; width: max-content; max-width: 310px;
    padding: 9px 12px; border-radius: 9px; font-size: 12.5px; font-weight: 400; line-height: 1.55;
    color: #f8fafc; background: #020617; border: 1px solid rgba(245,158,11,0.48);
    box-shadow: 0 12px 30px rgba(0,0,0,0.62); pointer-events: none;
    opacity: 0; visibility: hidden; transition: opacity .12s ease; z-index: 9999; white-space: normal;
  }
  #zyTipBox.show { opacity: 1; visibility: visible; }

  /* Buttons & Inputs */
  .btn {
    border: none; border-radius: 8px; padding: 8px 14px; cursor: pointer; font-weight: 600; font-size: 0.85rem;
    color: #fff; background: #2563eb; display: inline-flex; align-items: center; gap: 6px; text-decoration: none;
    transition: opacity .12s;
  }
  .btn:hover { opacity: 0.9; }
  .btn-amber { background: linear-gradient(135deg, #f59e0b, #d97706); }
  .btn-ghost { background: rgba(148,163,184,0.12); color: var(--text); border: 1px solid var(--border); }
  .btn-red { background: rgba(239,68,68,0.18); color: #fca5a5; border: 1px solid rgba(239,68,68,0.38); }
  .btn-green { background: rgba(34,197,94,0.18); color: #86efac; border: 1px solid rgba(34,197,94,0.38); }
  .btn-sm { padding: 4px 10px; font-size: 0.78rem; border-radius: 7px; }
  input, select, textarea {
    background: #0b1120; border: 1px solid var(--border); color: var(--text);
    border-radius: 8px; padding: 8px 10px; font-size: 0.86rem; width: 100%;
  }
  label.fld { display: flex; align-items: center; gap: 5px; font-size: 0.82rem; color: var(--muted); margin-bottom: 5px; }

  /* Tables & Badges */
  table { width: 100%; border-collapse: collapse; font-size: 0.83rem; }
  th, td { text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--border); vertical-align: middle; }
  th { color: var(--muted); font-weight: 600; white-space: nowrap; }
  .badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.74rem; font-weight: 600; white-space: nowrap; }
  .b-ok { background: rgba(34,197,94,0.16); color: #86efac; }
  .b-warn { background: rgba(245,158,11,0.16); color: #fcd34d; }
  .b-err { background: rgba(239,68,68,0.16); color: #fca5a5; }
  .b-info { background: rgba(56,189,248,0.16); color: #7dd3fc; }
  .b-ultra { background: rgba(167,139,250,0.2); color: #ddd6fe; }
  .b-dim { background: rgba(148,163,184,0.1); color: #64748b; }
  .row-flex { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .tok-sub { display: block; font-size: 0.72rem; color: var(--muted); margin-top: 2px; }

  /* Action Hero Tiles */
  .hero-actions { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 12px; margin-bottom: 16px; }
  .hero-tile {
    background: var(--card2); border: 1px solid var(--border); border-radius: 12px; padding: 16px;
    display: flex; flex-direction: column; justify-content: space-between; gap: 12px;
  }
  .hero-tile strong { font-size: 0.96rem; display: flex; align-items: center; gap: 6px; }

  /* Modal */
  .modal-bg {
    position: fixed; inset: 0; background: rgba(2,6,23,0.72); display: none;
    align-items: center; justify-content: center; padding: 16px; z-index: 300;
  }
  .modal-bg.open { display: flex; }
  .modal {
    width: 100%; max-width: 560px; background: var(--card); border: 1px solid var(--border);
    border-radius: 14px; padding: 20px 22px; box-shadow: 0 20px 60px rgba(0,0,0,0.6);
  }
  .modal h3 { margin: 0 0 14px; display: flex; justify-content: space-between; align-items: center; }

  pre.logbox {
    background: #050914; border: 1px solid var(--border); border-radius: 10px; padding: 12px;
    max-height: 380px; overflow: auto; font-size: 0.78rem; color: #cbd5e1; white-space: pre-wrap;
  }
  .toast {
    position: fixed; right: 20px; bottom: 20px; background: #1e293b; border: 1px solid var(--accent);
    padding: 10px 16px; border-radius: 10px; opacity: 0; pointer-events: none; transition: opacity .2s; z-index: 400;
  }
  .toast.show { opacity: 1; }
  @media (max-width: 860px) {
    body { flex-direction: column; }
    nav.sidebar { width: 100%; flex-direction: row; overflow-x: auto; border-right: none; border-bottom: 1px solid var(--border); }
    .logo, .nav-group { display: none; }
  }
</style>
</head>
<body>
<nav class="sidebar">
  <div class="logo">🥚 Egg-Relay-ZY</div>

  <div class="nav-group">日常管理</div>
  <button class="nav-btn active" onclick="showTab('accounts', this)">🤖 Google 账号池</button>
  <button class="nav-btn" onclick="showTab('keys', this)">🔑 群友与分 Key</button>
  <button class="nav-btn" onclick="showTab('models', this)">🎛️ 模型与订阅表</button>
  <button class="nav-btn" onclick="showTab('mihomo', this)">🌐 500G 出口代理</button>

  <div class="nav-group">监控与运维</div>
  <button class="nav-btn" onclick="showTab('monitor', this)">📊 VPS 与号池监控</button>
  <button class="nav-btn" onclick="showTab('logs', this)">📜 隐私调用日志</button>
  <button class="nav-btn" onclick="showTab('settings', this)">⚙️ 站点与 Discord</button>
  <button class="nav-btn" onclick="showTab('ops', this)">🧳 迁机与服务日志</button>

  <div style="margin-top:auto; padding-top:12px; border-top:1px solid var(--border); display:flex; flex-direction:column; gap:4px;">
    <a class="nav-btn" href="/portal" target="_blank">🔗 打开群友门户</a>
    <a class="nav-btn" href="/upstream/#/accounts" target="_blank">🧭 上游原版高级页</a>
    <button class="nav-btn" onclick="logoutAdmin()">🚪 退出登录</button>
  </div>
</nav>

<main>
  <!-- ==================== 1. GOOGLE 账号池（傻瓜操作向导） ==================== -->
  <section id="tab-accounts" class="panel active">
    <div class="page-head">
      <h2>
        🤖 Google 账号池
        <span class="tip" tabindex="0" data-tip="最推荐「本地官登一键抓号」：在你自己电脑上弹开正版 Chrome/Edge 官方 AI Studio 登录页，0 延迟、原生支持 YubiKey/Passkey、零异地登录风控；登完自动提取全部 HttpOnly Cookie 加密推送到 Altare 并自动识别 Pro/Ultra 档位！">?</span>
      </h2>
      <div class="row-flex">
        <a class="btn btn-amber" href="/__zy/admin/accounts/local-login-bat" onclick="toast('已生成 10 分钟一次性安全登录脚本，双击运行即可！')">💻 本地官登一键抓号 (.bat)</a>
        <button class="btn btn-ghost" onclick="openModal('modalImportAcc')">📋 粘贴 Cookie</button>
        <button class="btn btn-ghost" onclick="loadAccountsTab()">刷新</button>
      </div>
    </div>

    <div class="hero-actions">
      <div class="hero-tile" style="border-color: rgba(245,158,11,0.42);">
        <strong>
          💻 方式一：本地官方 AI Studio 登录自动抓号（强烈推荐）
          <span class="tip" tabindex="0" data-tip="在你本机正版 Chrome/Edge 中直接登录 Google AI Studio（支持 YubiKey/Passkey/无异地风控/0延迟），无需装插件、无需 F12 抠 Cookie。脚本内置 10 分钟一次性安全令牌，登完自动推送至 VPS 入库。">?</span>
        </strong>
        <div class="row-flex">
          <a class="btn btn-amber btn-sm" href="/__zy/admin/accounts/local-login-bat" onclick="toast('下载完成，双击 egg-relay-local-login.bat 登录即可！')">⬇️ 一键下载本地官登器 (.bat)</a>
          <button class="btn btn-ghost btn-sm" onclick="openModal('modalLocalGuide')">使用说明</button>
        </div>
      </div>
      <div class="hero-tile">
        <strong>
          🧩 备用方式：插件 / 粘贴 Cookie / 远程应急
          <span class="tip" tabindex="0" data-tip="平时用方式一最稳最快。若在无电脑的手机上应急，可点「远程登录」；或使用浏览器插件/手动粘贴 Cookie JSON。">?</span>
        </strong>
        <div class="row-flex">
          <a class="btn btn-ghost btn-sm" href="/__zy/admin/extension/download">⬇️ 浏览器插件</a>
          <button class="btn btn-ghost btn-sm" onclick="openModal('modalImportAcc')">粘贴 Cookie</button>
          <button class="btn btn-ghost btn-sm" onclick="openWebLogin(true)">远程应急登录</button>
        </div>
      </div>
    </div>

    <div class="card">
      <h3>
        <span class="h-title">已入库 Google 账号 <span class="tip" tabindex="0" data-tip="支持混合放入 Pro 与 Ultra 账号。系统默认按 quota_balanced 策略对每个模型按剩余比例均衡消耗，单模型 429 仅冷却该模型。">?</span></span>
        <span class="muted" id="accCountLabel"></span>
      </h3>
      <div style="overflow-x:auto;"><table id="accountsTable"></table></div>
    </div>
  </section>

  <!-- ==================== 2. 群友与分 KEY ==================== -->
  <section id="tab-keys" class="panel">
    <div class="page-head">
      <h2>
        🔑 群友与分 Key
        <span class="tip" tabindex="0" data-tip="仅 HTTP 200 成功响应扣 1 次，失败或取消不扣次；并发受事务锁保护绝不超发。所有群友默认开启隐私隔离（不落盘聊天内容）。">?</span>
      </h2>
      <div class="row-flex">
        <button class="btn btn-amber" onclick="openModal('modalNewKey')">➕ 签发手工 Key</button>
        <button class="btn btn-ghost" onclick="loadKeysTab()">刷新</button>
      </div>
    </div>

    <div class="card">
      <h3>
        <span class="h-title">👥 Discord 社区领蛋成员 <span class="tip" tabindex="0" data-tip="1 个 Discord 账号对应 1 份每日额度账本；群友自助重置 Key 后旧 Key 立即作废，今日已用次数保留。">?</span></span>
      </h3>
      <div style="overflow-x:auto;"><table id="dcUsersTable"></table></div>
    </div>

    <div class="card">
      <h3>
        <span class="h-title">🗝️ 全站 API Key 列表 <span class="tip" tabindex="0" data-tip="可独立启停、开关隐私正文留存或删除任意 Key。">?</span></span>
      </h3>
      <div style="overflow-x:auto;"><table id="allKeysTable"></table></div>
    </div>
  </section>

  <!-- ==================== 3. 模型与订阅规则表（先看参考表，再调下方配额） ==================== -->
  <section id="tab-models" class="panel">
    <div class="page-head">
      <h2>
        🎛️ 模型配额与订阅规则
        <span class="tip" tabindex="0" data-tip="先看上方 Google AI Studio 实时同步的模型权限、次数与 Token 上限参考表，再在下方按需调整群友每日公益默认配额（太平洋时间 00:00 自动刷新）。">?</span>
      </h2>
      <button class="btn btn-ghost" onclick="loadModelsTab()">🔄 同步实时模型</button>
    </div>

    <div class="card">
      <h3>
        <span class="h-title">📋 Google AI Studio 实时模型与订阅档位参考表 <span class="tip" tabindex="0" data-tip="自动对齐已登录账号从 Google AI Studio ListModels 拉取的真实在线模型（已剔除下线的 4A/Argon），展示各档位每日次数与 Token 上限。">?</span></span>
        <span class="muted" id="liveModelCountBadge"></span>
      </h3>
      <div style="overflow-x:auto;"><table id="tierRefTable"></table></div>
    </div>

    <div class="card">
      <h3>
        <span class="h-title">🥚 公益站每日默认配额桶（对照上方参考表调整） <span class="tip" tabindex="0" data-tip="默认 4C / 4N / 4H / 3.1-Pro 各 25 次，Flash / Flash-Lite / Gemma 各 50 次，Nano Banana 生图 10 次。点「改额度」即时生效。">?</span></span>
        <button class="btn btn-amber btn-sm" onclick="openModal('modalBucket')">➕ 新增/编辑模型桶</button>
      </h3>
      <div class="grid-4" id="bucketsGrid"></div>
    </div>

    <div class="card">
      <h3>
        <span class="h-title">💳 外部 API / 赠金上游接口（预留） <span class="tip" tabindex="0" data-tip="以后若拿到 Google Cloud 赠金、Gemini API Key 或第三方 OpenAI 兼容额度，可直接接入独立上游池与账号池统一对外分发。">?</span></span>
        <a class="btn btn-ghost btn-sm" href="/upstream/#/upstreams" target="_blank">打开独立上游管理 ↗</a>
      </h3>
      <div class="muted">当前使用个人 Pro / Ultra 账号池供电；独立 API / 赠金上游接口已就绪，需要时点击右侧即可接入。</div>
    </div>
  </section>

  <!-- ==================== 4. 500G 出口代理 ==================== -->
  <section id="tab-mihomo" class="panel">
    <div class="page-head">
      <h2>
        🌐 500G 出口代理（Mihomo）
        <span class="tip" tabindex="0" data-tip="严格绑定 127.0.0.1 且 allow-lan: false，对外零开放，100% 遵守 Altare 禁止公开代理条款；仅服务本机 aistudio-api 访问 Google 防风控。">?</span>
      </h2>
      <button class="btn btn-ghost" onclick="loadMihomoTab()">刷新</button>
    </div>

    <div class="card">
      <h3>导入 Clash YAML 订阅</h3>
      <div class="row-flex">
        <input id="mihomoSubUrl" placeholder="粘贴 500G 机场 Clash / Mihomo YAML 订阅链接..." style="flex:1;" />
        <button class="btn btn-amber" onclick="importMihomoSub()">拉取并热重载</button>
        <button class="btn btn-ghost" onclick="testMihomoDelays()">⚡ 测 Google 延迟</button>
      </div>
      <div class="muted" id="mihomoStatusLine" style="margin-top:10px;"></div>
    </div>

    <div class="card">
      <h3>出口节点列表</h3>
      <div style="overflow-x:auto;"><table id="mihomoNodesTable"></table></div>
    </div>
  </section>

  <!-- ==================== 5. 纯数据流监控大屏 ==================== -->
  <section id="tab-monitor" class="panel">
    <div class="page-head">
      <h2>
        📊 VPS 与号池监控大屏
        <span class="tip" tabindex="0" data-tip="纯监控视图：实时查看 VPS 硬件负载、四大核心进程健康，以及所有账号在全系列 Google 模型上的次数 + Token 双维度均衡消耗。">?</span>
      </h2>
      <button class="btn btn-ghost" onclick="loadMonitorTab()">刷新数据</button>
    </div>

    <div class="grid-4" id="vpsKpis"></div>

    <div class="card">
      <h3>🩺 组件运行状态</h3>
      <div class="grid-4" id="svcHealth"></div>
    </div>

    <div class="card">
      <h3>
        <span class="h-title">
          ⚖️ 账号 × 全系列模型 双维度均衡矩阵
          <span class="tip" tabindex="0" data-tip="每格同时显示「已用/上限次数」与「已用/上限 Token」。标灰「仅 Ultra / 需 Pro+」表示该账号订阅等级不支持此模型，不会误派请求。">?</span>
        </span>
        <div class="row-flex">
          <select id="rotatorStrategySel" style="width:auto;">
            <option value="quota_balanced">比例均衡 quota_balanced（推荐）</option>
            <option value="per_model_round_robin">分模型轮询 per_model_round_robin</option>
            <option value="least_used">最少使用 least_used</option>
            <option value="sticky">粘性优先 sticky</option>
          </select>
          <button class="btn btn-amber btn-sm" onclick="saveStrategy()">切换策略</button>
        </div>
      </h3>
      <div style="overflow-x:auto;"><table id="matrixTable"></table></div>
    </div>
  </section>

  <!-- ==================== 6. 隐私调用日志 ==================== -->
  <section id="tab-logs" class="panel">
    <div class="page-head">
      <h2>
        📜 隐私调用日志
        <span class="tip" tabindex="0" data-tip="默认仅记录时间、Key、协议、模型、状态码、耗时与 Token，绝不落盘群友聊天正文。">?</span>
      </h2>
      <div class="row-flex">
        <input id="logSearch" placeholder="按 Key / 模型 / 报错搜索..." style="width:220px;" />
        <button class="btn btn-ghost" onclick="loadLogsTab()">搜索</button>
      </div>
    </div>
    <div class="card">
      <div style="overflow-x:auto;"><table id="logsTable"></table></div>
    </div>
  </section>

  <!-- ==================== 7. 站点与 DISCORD 配置 ==================== -->
  <section id="tab-settings" class="panel">
    <div class="page-head">
      <h2>⚙️ 站点与 Discord 配置</h2>
      <button class="btn btn-amber" onclick="saveSettings()">保存全部设置</button>
    </div>
    <div class="card">
      <div class="grid-2">
        <div>
          <label class="fld">站点名称</label>
          <input id="set_site_title" />
        </div>
        <div>
          <label class="fld">公网域名 Base URL <span class="tip" tabindex="0" data-tip="绑定固定域名后填写（如 https://egg.yourdomain.me）；留空则自动沿用当前访问地址。">?</span></label>
          <input id="set_public_base_url" placeholder="https://egg.yourdomain.me" />
        </div>
        <div>
          <label class="fld">Discord Client ID <span class="tip" tabindex="0" data-tip="在 Discord Developer Portal 创建 Application -> OAuth2 复制 Client ID，无需拉 Bot 进群。">?</span></label>
          <input id="set_discord_client_id" />
        </div>
        <div>
          <label class="fld">Discord Client Secret <span class="tip" tabindex="0" data-tip="出于安全不会明文回显，留空表示保持当前已保存的 Secret。">?</span></label>
          <input id="set_discord_client_secret" type="password" placeholder="留空不修改" />
        </div>
        <div>
          <label class="fld">目标服务器 Guild ID <span class="tip" tabindex="0" data-tip="如类脑服务器 ID；多个服务器用英文逗号分隔。开启 Discord 开发者模式右键服务器图标即可复制 ID。">?</span></label>
          <input id="set_discord_allowed_guild_ids" />
        </div>
        <div>
          <label class="fld">目标服务器展示名称</label>
          <input id="set_discord_guild_name" />
        </div>
        <div>
          <label class="fld">Discord Redirect URI <span class="tip" tabindex="0" data-tip="留空自动拼为 当前域名/auth/discord/callback，需与 Discord 后台 Redirects 完全一致。">?</span></label>
          <input id="set_discord_redirect_uri" />
        </div>
        <div>
          <label class="fld">社区服务器邀请链接（选填）</label>
          <input id="set_discord_guild_invite_url" />
        </div>
        <div>
          <label class="fld">Discord 核验模式 <span class="tip" tabindex="0" data-tip="默认纯 OAuth2 成员核验（零 Bot 权限）；已预留 Bot Role 分档扩展接口。">?</span></label>
          <select id="set_discord_auth_mode">
            <option value="oauth_guild">纯 OAuth2 服务器成员核验（推荐）</option>
            <option value="bot_role">Bot 身份组分档（预留）</option>
          </select>
        </div>
        <div>
          <label class="fld">全局隐私正文开关 <span class="tip" tabindex="0" data-tip="强烈建议保持 0（关闭），仅排障时临时打开并配合单 Key 开关使用。">?</span></label>
          <select id="set_global_save_payload">
            <option value="0">0 — 严格隐私隔离（推荐）</option>
            <option value="1">1 — 允许按 Key 单独留存</option>
          </select>
        </div>
      </div>
      <div style="margin-top:14px;">
        <label class="fld">门户顶部公告</label>
        <textarea id="set_site_announcement" rows="2"></textarea>
      </div>
    </div>
  </section>

  <!-- ==================== 8. 一键迁机 & 服务日志 ==================== -->
  <section id="tab-ops" class="panel">
    <div class="page-head">
      <h2>
        🧳 迁机与服务日志
        <span class="tip" tabindex="0" data-tip="一键打包 SQLite 热备、Google 账号 Cookie 与 Mihomo 配置。迁往 GitHub 教育包 DigitalOcean/Azure 时导入此包并沿用同一 Cloudflare Tunnel Token，全站域名与群友 Key 零变化。">?</span>
      </h2>
    </div>
    <div class="card">
      <h3>一键无痛迁机包</h3>
      <div class="row-flex">
        <a class="btn btn-amber" href="/__zy/admin/backup/export">⬇️ 导出迁移包 (.tar.gz)</a>
        <input type="file" id="migFileInput" accept=".tar.gz,.tgz" style="width:260px;" />
        <button class="btn btn-green" onclick="importMigration()">⬆️ 导入迁移包</button>
      </div>
    </div>
    <div class="card">
      <h3>
        <span>📄 组件运行日志</span>
        <div class="row-flex">
          <select id="logCompSel" style="width:150px;" onchange="loadCompLog()">
            <option value="gateway">gateway</option>
            <option value="aistudio">aistudio-api</option>
            <option value="mihomo">mihomo</option>
            <option value="cloudflared">cloudflared</option>
          </select>
          <button class="btn btn-ghost btn-sm" onclick="loadCompLog()">刷新</button>
          <button class="btn btn-red btn-sm" onclick="restartComp()">重启服务</button>
        </div>
      </h3>
      <pre class="logbox" id="compLogBox">加载中...</pre>
    </div>
  </section>
</main>

<!-- ==================== MODALS ==================== -->
<!-- ==================== LIVE OFFICIAL AI STUDIO LOGIN MODAL ==================== -->
<div class="modal-bg" id="modalWebLogin">
  <div class="modal" style="max-width: 1140px; padding: 14px 16px;">
    <div class="row-flex" style="justify-content: space-between; margin-bottom: 10px;">
      <div class="row-flex">
        <b>🌐 官方 Google AI Studio 网页直登</b>
        <span class="badge b-warn" id="wlBadge">正在启动浏览器...</span>
      </div>
      <div class="row-flex">
        <button class="btn btn-ghost btn-sm" onclick="wlSend({type:'back'})">← 后退</button>
        <button class="btn btn-ghost btn-sm" onclick="wlSend({type:'reload'})">↻ 刷新</button>
        <button class="btn btn-green btn-sm" id="btnWlCapture" onclick="captureWebLogin()">✅ 我已登录，立即抓取入库</button>
        <button class="btn btn-red btn-sm" onclick="closeWebLogin()">关闭</button>
      </div>
    </div>
    <div class="row-flex" style="margin-bottom: 8px;">
      <input id="wlUrlBar" value="https://aistudio.google.com/" style="flex:1; font-size:0.8rem; padding:5px 9px;"
        onkeydown="if(event.key==='Enter')wlSend({type:'navigate', url:this.value})" />
      <input id="wlPasteBox" placeholder="快速输入/粘贴邮箱、密码或验证码，按回车发送" style="width:310px; font-size:0.8rem; padding:5px 9px;"
        onkeydown="if(event.key==='Enter'){wlSendText();}" />
      <button class="btn btn-ghost btn-sm" onclick="wlSendText()">发送文本</button>
    </div>
    <div style="background:#000; border:1px solid var(--border); border-radius:10px; overflow:hidden; position:relative; text-align:center;">
      <canvas id="wlCanvas" width="1100" height="720" tabindex="0"
        style="width:100%; max-height:70vh; aspect-ratio:1100/720; display:block; cursor:pointer; outline:none;"></canvas>
    </div>
  </div>
</div>

<div class="modal-bg" id="modalLocalGuide" onclick="if(event.target===this)closeModal('modalLocalGuide')">
  <div class="modal">
    <h3><span>💻 本地官方 AI Studio 登录同步（超简单 2 步）</span><button class="btn btn-ghost btn-sm" onclick="closeModal('modalLocalGuide')">✕</button></h3>
    <ol style="padding-left:18px; line-height:1.85;">
      <li>点击 <b>「⬇️ 一键下载本地官登器 (.bat)」</b> 并<b>双击运行</b>（无需装 Python 或插件，使用 Windows 原生功能）。</li>
      <li>电脑会自动弹开你本机的正版 Chrome / Edge 并打开官方 <code>aistudio.google.com</code>，用你的 <b>YubiKey / Passkey / Google 账号</b>正常登录。</li>
      <li>进入 AI Studio 主界面后，黑框会自动抓取全部 <code>HttpOnly</code> Cookie、识别 Pro/Ultra 档位并推送回 Altare，提示 🎉 成功后关闭窗口即可，<b>之后电脑关机照常 24h 运行</b>！</li>
    </ol>
    <div class="row-flex" style="justify-content:flex-end; margin-top:12px;">
      <a class="btn btn-amber btn-sm" href="/__zy/admin/accounts/local-login-bat" onclick="closeModal('modalLocalGuide');toast('已下载，双击运行即可！')">⬇️ 立即下载 (.bat)</a>
    </div>
  </div>
</div>

<div class="modal-bg" id="modalExtGuide" onclick="if(event.target===this)closeModal('modalExtGuide')">
  <div class="modal">
    <h3><span>🧩 浏览器一键抓号插件（3 步）</span><button class="btn btn-ghost btn-sm" onclick="closeModal('modalExtGuide')">✕</button></h3>
    <ol style="padding-left:18px; line-height:1.8;">
      <li>点击「下载插件 (.zip)」并解压到一个固定文件夹。</li>
      <li>在 Edge 打开 <code>edge://extensions</code>（或 Chrome 打开 <code>chrome://extensions</code>），右上角打开<b>「开发人员模式」</b>→ 点<b>「加载解压缩的扩展」</b>选择解压目录。</li>
      <li>在浏览器正常登录 <code>aistudio.google.com</code>，点插件图标 → 点<b>「复制 Cookie JSON」</b>，回来贴进「➕ 导入账号」即可自动识别所有登录的 Pro/Ultra 账号！（以后电脑关机照常 24h 运行）</li>
    </ol>
    <div class="row-flex" style="justify-content:flex-end; margin-top:12px;">
      <a class="btn btn-amber btn-sm" href="/__zy/admin/extension/download">⬇️ 下载插件 (.zip)</a>
      <button class="btn btn-ghost btn-sm" onclick="closeModal('modalExtGuide');openModal('modalImportAcc')">去粘贴导入</button>
    </div>
  </div>
</div>

<div class="modal-bg" id="modalImportAcc" onclick="if(event.target===this)closeModal('modalImportAcc')">
  <div class="modal">
    <h3><span>➕ 导入 Google 账号（自动探测多号与档位）</span><button class="btn btn-ghost btn-sm" onclick="closeModal('modalImportAcc')">✕</button></h3>
    <div style="margin-bottom:10px;">
      <label class="fld">账号备注前缀</label>
      <input id="impAccPrefix" value="Google" />
    </div>
    <div>
      <label class="fld">Cookie 内容 <span class="tip" tabindex="0" data-tip="粘贴插件复制的 Cookie JSON、Cookie-Editor JSON 或原始 Cookie 请求头，后端自动探测 u/0, u/1... 并识别 Pro/Ultra 档位。">?</span></label>
      <textarea id="impAccCookies" rows="6" placeholder="粘贴 Cookie JSON 或 Cookie 字符串..."></textarea>
    </div>
    <div class="row-flex" style="justify-content:flex-end; margin-top:14px;">
      <button class="btn btn-ghost" onclick="closeModal('modalImportAcc')">取消</button>
      <button class="btn btn-amber" id="btnDoImportAcc" onclick="doImportAccounts()">开始探测并导入</button>
    </div>
  </div>
</div>

<div class="modal-bg" id="modalNewKey" onclick="if(event.target===this)closeModal('modalNewKey')">
  <div class="modal">
    <h3><span>➕ 签发手工独立 Key</span><button class="btn btn-ghost btn-sm" onclick="closeModal('modalNewKey')">✕</button></h3>
    <div class="grid-2" style="gap:10px;">
      <div><label class="fld">备注名</label><input id="mkName" placeholder="如 亲友A" /></div>
      <div><label class="fld">每分钟限速 (RPM)</label><input id="mkRpm" type="number" value="10" /></div>
      <div><label class="fld">4C 日额</label><input id="mk4C" type="number" value="25" /></div>
      <div><label class="fld">4N 日额</label><input id="mk4N" type="number" value="25" /></div>
      <div><label class="fld">4H 日额</label><input id="mk4H" type="number" value="25" /></div>
      <div><label class="fld">3.8 Flash 日额</label><input id="mkFlash" type="number" value="50" /></div>
      <div><label class="fld">生命周期总次 (-1 不限)</label><input id="mkTotal" type="number" value="-1" /></div>
      <div>
        <label class="fld">有效期</label>
        <select id="mkExpHours">
          <option value="">永久有效</option><option value="24">1 天</option>
          <option value="168">7 天</option><option value="720">30 天</option>
        </select>
      </div>
    </div>
    <div style="margin-top:10px;">
      <label class="fld">模型/桶白名单（留空全部可用，逗号分隔，如 4C,4N,4H）</label>
      <input id="mkModels" placeholder="留空表示全部模型可用" />
    </div>
    <div class="row-flex" style="justify-content:flex-end; margin-top:14px;">
      <button class="btn btn-ghost" onclick="closeModal('modalNewKey')">取消</button>
      <button class="btn btn-amber" onclick="createManualKey()">创建并复制 Key</button>
    </div>
  </div>
</div>

<div class="modal-bg" id="modalEditUser" onclick="if(event.target===this)closeModal('modalEditUser')">
  <div class="modal">
    <h3><span id="editUserTitle">调整用户额度</span><button class="btn btn-ghost btn-sm" onclick="closeModal('modalEditUser')">✕</button></h3>
    <input type="hidden" id="euDiscordId" />
    <div class="grid-2" style="gap:10px;">
      <div><label class="fld">4C 日额</label><input id="eu4C" type="number" value="25" /></div>
      <div><label class="fld">4N 日额</label><input id="eu4N" type="number" value="25" /></div>
      <div><label class="fld">4H 日额</label><input id="eu4H" type="number" value="25" /></div>
      <div><label class="fld">3.1 Pro 日额</label><input id="euPro" type="number" value="25" /></div>
      <div><label class="fld">3.8 Flash / Lite 日额</label><input id="euFlash" type="number" value="50" /></div>
      <div><label class="fld">每分钟限速 (RPM)</label><input id="euRpm" type="number" value="10" /></div>
    </div>
    <div class="row-flex" style="justify-content:flex-end; margin-top:14px;">
      <button class="btn btn-ghost" onclick="closeModal('modalEditUser')">取消</button>
      <button class="btn btn-amber" onclick="saveUserQuota()">保存覆写</button>
    </div>
  </div>
</div>

<div class="modal-bg" id="modalBucket" onclick="if(event.target===this)closeModal('modalBucket')">
  <div class="modal">
    <h3><span>🎛️ 编辑模型配额桶</span><button class="btn btn-ghost btn-sm" onclick="closeModal('modalBucket')">✕</button></h3>
    <div class="grid-2" style="gap:10px;">
      <div><label class="fld">桶 ID（如 4C / 3.8-Flash）</label><input id="bkId" /></div>
      <div><label class="fld">展示名称</label><input id="bkName" /></div>
      <div><label class="fld">公益默认日额（0=关闭, -1=不限）</label><input id="bkLimit" type="number" value="25" /></div>
      <div><label class="fld">匹配关键词（逗号分隔）</label><input id="bkPatterns" /></div>
    </div>
    <div class="row-flex" style="justify-content:flex-end; margin-top:14px;">
      <button class="btn btn-ghost" onclick="closeModal('modalBucket')">取消</button>
      <button class="btn btn-amber" onclick="saveBucket()">保存</button>
    </div>
  </div>
</div>

<div class="toast" id="toast"></div>
<div id="zyTipBox" role="tooltip"></div>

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
  setTimeout(() => el.classList.remove('show'), 2500);
}
function openModal(id) { document.getElementById(id).classList.add('open'); }
function closeModal(id) { document.getElementById(id).classList.remove('open'); }
function fmtTok(n) {
  n = Number(n || 0);
  if (n >= 1e6) return (n / 1e6).toFixed(1) + 'M';
  if (n >= 1e3) return (n / 1e3).toFixed(0) + 'K';
  return String(n);
}
function escAttr(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
window._BUCKETS = [];

function showTab(name, btn) {
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  if (btn) btn.classList.add('active');
  if (name === 'accounts') loadAccountsTab();
  if (name === 'keys') loadKeysTab();
  if (name === 'models') loadModelsTab();
  if (name === 'mihomo') loadMihomoTab();
  if (name === 'monitor') loadMonitorTab();
  if (name === 'logs') loadLogsTab();
  if (name === 'settings') loadSettingsTab();
  if (name === 'ops') loadCompLog();
}

async function initCsrf() {
  try {
    const z = await fetch('/__zy/admin/csrf').then(r => r.json());
    if (z && z.csrf) CSRF = z.csrf;
  } catch {}
}
async function logoutAdmin() {
  await api('/__gateway/logout', { method: 'POST' });
  window.location.href = '/login';
}

/* ==================== 1. ACCOUNTS ==================== */
async function loadAccountsTab() {
  try {
    const d = await api('/__zy/admin/accounts');
    const accs = d.accounts || [];
    document.getElementById('accCountLabel').textContent = `共 ${accs.length} 个账号`;
    const rows = accs.map(a => {
      const t = (a.tier || 'Free');
      const tCls = t.toLowerCase().includes('ultra') ? 'b-ultra' : (t.toLowerCase() === 'pro' ? 'b-info' : 'b-dim');
      const stBadge = a.session_expired ? '<span class="badge b-err">Cookie失效</span>' :
                      (!a.enabled ? '<span class="badge b-warn">已停用</span>' : '<span class="badge b-ok">在线可用</span>');
      const primaryAcc = (a.email && (!a.name || a.name === 'Google')) ? a.email : (a.name || a.email || a.id);
      const subAcc = (a.email && primaryAcc !== a.email)
        ? a.email
        : (a.email ? `${a.name || 'Google'} · ${a.id}` : `未检测邮箱 · ${a.id}`);
      return `<tr>
        <td><b>${primaryAcc}</b><div class="muted">${subAcc}</div></td>
        <td><span class="badge ${tCls}">${t}</span></td>
        <td>${stBadge}</td>
        <td>${a.today_total_requests || 0} 次 <span class="tok-sub">${fmtTok(a.today_total_tokens)} tok</span></td>
        <td class="row-flex">
          <button class="btn btn-ghost btn-sm" onclick="accAction('${a.id}','toggle')">${a.enabled ? '停用' : '启用'}</button>
          <button class="btn btn-ghost btn-sm" onclick="accAction('${a.id}','detect_tier')">测档位</button>
          <button class="btn btn-ghost btn-sm" onclick="accAction('${a.id}','clear_cooldown')">清冷却</button>
          <button class="btn btn-red btn-sm" onclick="if(confirm('确认删除该账号？'))accAction('${a.id}','delete')">删除</button>
        </td>
      </tr>`;
    }).join('');
    document.getElementById('accountsTable').innerHTML =
      '<thead><tr><th>账号 / 邮箱</th><th>订阅档位</th><th>状态</th><th>今日消耗</th><th>操作</th></tr></thead><tbody>' +
      (rows || '<tr><td colspan="5" class="muted" style="padding:18px 10px;">尚未添加 Google 账号，请点击上方「下载插件」或「➕ 导入账号」快速入库。</td></tr>') + '</tbody>';
  } catch (e) { toast('读取账号池失败: ' + e.message); }
}
async function doImportAccounts() {
  const cookies = document.getElementById('impAccCookies').value.trim();
  const name_prefix = document.getElementById('impAccPrefix').value.trim() || 'Google';
  if (!cookies) return toast('请先粘贴 Cookie');
  const btn = document.getElementById('btnDoImportAcc');
  btn.disabled = true; btn.textContent = '探测中...';
  try {
    const r = await api('/__zy/admin/accounts/probe-import', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ cookies, name_prefix })
    });
    toast(`导入成功！共探测入库 ${r.imported_count || 0} 个 Google 账号`);
    document.getElementById('impAccCookies').value = '';
    closeModal('modalImportAcc');
    loadAccountsTab();
  } catch (e) { toast('导入失败: ' + e.message); }
  finally { btn.disabled = false; btn.textContent = '开始探测并导入'; }
}
async function accAction(id, action) {
  try {
    await api(`/__zy/admin/accounts/${id}/action`, {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ action })
    });
    toast('操作成功');
    loadAccountsTab();
  } catch (e) { toast(e.message); }
}

/* ==================== 2. KEYS ==================== */
async function loadKeysTab() {
  try {
    const d = await api('/__zy/admin/keys-overview');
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
          <button class="btn btn-ghost btn-sm" data-did="${escAttr(u.discord_id)}" data-uname="${escAttr(u.global_name || u.username)}" onclick="openEditUser(this.dataset.did, this.dataset.uname)">调额度</button>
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
      '3.8-Flash': Number(document.getElementById('mkFlash').value || 50),
      'Flash-Lite': Number(document.getElementById('mkFlash').value || 50),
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
    toast('已创建并复制: ' + r.key.key_preview);
    closeModal('modalNewKey');
    loadKeysTab();
  } catch (e) { toast(e.message); }
}
function openEditUser(did, name) {
  document.getElementById('euDiscordId').value = did;
  document.getElementById('editUserTitle').textContent = `调整「${name}」个人额度`;
  openModal('modalEditUser');
}
async function saveUserQuota() {
  const did = document.getElementById('euDiscordId').value;
  const proVal = Number(document.getElementById('euPro').value || 25);
  const flashVal = Number(document.getElementById('euFlash').value || 50);
  try {
    await api(`/__zy/admin/discord-users/${did}`, {
      method: 'PATCH', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({
        custom_bucket_limits: {
          '4C': Number(document.getElementById('eu4C').value || 25),
          '4N': Number(document.getElementById('eu4N').value || 25),
          '4H': Number(document.getElementById('eu4H').value || 25),
          '3.1-Pro': proVal,
          '3.8-Flash': flashVal,
          'Flash-Lite': flashVal,
        },
        custom_rpm_limit: Number(document.getElementById('euRpm').value || 10),
      })
    });
    toast('已保存单人额度覆写');
    closeModal('modalEditUser');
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

/* ==================== 3. MODELS & TIER REFERENCE ==================== */
async function loadModelsTab() {
  try {
    const d = await api('/__zy/admin/tier-reference');
    window._BUCKETS = d.buckets || [];
    document.getElementById('bucketsGrid').innerHTML = window._BUCKETS.map((b, idx) => `
      <div class="kpi">
        <div class="lbl">${b.display_name} <span class="tip" tabindex="0" data-tip="匹配关键词：${escAttr((b.match_patterns || []).join(', '))}">?</span></div>
        <div class="val" style="display:flex;justify-content:space-between;align-items:center;">
          <span>${b.default_daily_limit < 0 ? '不限' : b.default_daily_limit + ' 次/天'}</span>
          <button class="btn btn-ghost btn-sm" onclick="editBucket(window._BUCKETS[${idx}])">改额度</button>
        </div>
      </div>
    `).join('');

    if (d.live_model_count > 0) {
      document.getElementById('liveModelCountBadge').textContent = `已与 AI Studio 同步 (${d.live_model_count} 个在线模型)`;
    }
    const rows = (d.reference_rows || []).map(r => {
      const liveTag = r.live_discovered === true ? '<span class="badge b-ok" style="margin-left:6px;">在线</span>' :
                      (r.live_discovered === false ? '<span class="badge b-dim" style="margin-left:6px;">未发现</span>' : '');
      return `<tr>
        <td><b>${r.family}</b>${liveTag}<div class="muted" style="font-size:0.74rem;">${r.model_id || ''}</div></td>
        <td><span class="badge ${r.min_tier.includes('Ultra') ? 'b-ultra' : (r.min_tier.includes('Pro') ? 'b-info' : 'b-ok')}">${r.min_tier}</span></td>
        <td class="muted">${r.free}</td>
        <td class="muted">${r.plus}</td>
        <td>${r.pro}</td>
        <td><b>${r.ultra}</b></td>
      </tr>`;
    }).join('');
    document.getElementById('tierRefTable').innerHTML =
      '<thead><tr><th>模型家族（实测在线）</th><th>最低订阅</th><th>Free</th><th>Plus</th><th>Pro</th><th>Ultra / 20X</th></tr></thead><tbody>' + rows + '</tbody>';
  } catch (e) { toast(e.message); }
}
function editBucket(b) {
  document.getElementById('bkId').value = b.id || '';
  document.getElementById('bkName').value = b.display_name || '';
  document.getElementById('bkLimit').value = b.default_daily_limit ?? 25;
  document.getElementById('bkPatterns').value = (b.match_patterns || []).join(', ');
  openModal('modalBucket');
}
async function saveBucket() {
  const id = document.getElementById('bkId').value.trim();
  const display_name = document.getElementById('bkName').value.trim() || id;
  const default_daily_limit = Number(document.getElementById('bkLimit').value);
  const match_patterns = document.getElementById('bkPatterns').value.split(',').map(s => s.trim()).filter(Boolean);
  if (!id) return toast('请输入桶 ID');
  try {
    await api('/__zy/admin/buckets', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ id, display_name, default_daily_limit, match_patterns })
    });
    toast('已更新模型桶 ' + id);
    closeModal('modalBucket');
    loadModelsTab();
  } catch (e) { toast(e.message); }
}

/* ==================== 4. MIHOMO ==================== */
async function loadMihomoTab() {
  try {
    const d = await api('/__zy/admin/mihomo/status');
    document.getElementById('mihomoStatusLine').innerHTML =
      `状态：<b>${d.reachable ? '在线' : '未连接'}</b> · 本机出口：<code>${d.proxy_url}</code> · 当前节点：<b>${d.active_node || '-'}</b>` +
      (d.auto_resolved_node ? ` (自动: ${d.auto_resolved_node})` : '');
    const rows = (d.nodes || []).map(n => `<tr>
      <td><b>${n.name}</b> ${n.selected ? '<span class="badge b-ok">使用中</span>' : ''}</td>
      <td>${n.type}</td>
      <td>${n.delay_ms > 0 ? n.delay_ms + ' ms' : (n.delay_ms < 0 ? '超时' : '--')}</td>
      <td><button class="btn btn-ghost btn-sm" data-node="${escAttr(n.name)}" onclick="selectNode(this.dataset.node)">切换</button></td>
    </tr>`).join('');
    document.getElementById('mihomoNodesTable').innerHTML =
      '<thead><tr><th>节点</th><th>类型</th><th>Google 延迟</th><th>操作</th></tr></thead><tbody>' +
      (rows || '<tr><td colspan="4" class="muted">粘贴 Clash YAML 订阅并拉取后将在此显示全部节点。</td></tr>') + '</tbody>';
  } catch (e) { toast(e.message); }
}
async function importMihomoSub() {
  const url = document.getElementById('mihomoSubUrl').value.trim();
  if (!url) return toast('请先粘贴订阅链接');
  try {
    const r = await api('/__zy/admin/mihomo/subscribe', {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ url })
    });
    toast(`已导入 ${r.node_count} 个节点：${r.reload_message}`);
    loadMihomoTab();
  } catch (e) { toast(e.message); }
}
async function selectNode(name) {
  try {
    const r = await api('/__zy/admin/mihomo/select', {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ name })
    });
    toast(r.message);
    loadMihomoTab();
  } catch (e) { toast(e.message); }
}
async function testMihomoDelays() {
  toast('测速中...');
  try { await api('/__zy/admin/mihomo/test-delay', { method: 'POST' }); toast('测速完成'); loadMihomoTab(); }
  catch (e) { toast(e.message); }
}

/* ==================== 5. PURE MONITOR DASHBOARD ==================== */
async function loadMonitorTab() {
  try {
    const d = await api('/__zy/admin/overview');
    const v = d.vps || {};
    const s = d.summary || {};
    document.getElementById('vpsKpis').innerHTML = `
      <div class="kpi"><div class="lbl">CPU 负载</div><div class="val">${v.cpu_percent}% <span class="muted">(${v.cpu_cores}核)</span></div></div>
      <div class="kpi"><div class="lbl">内存占用</div><div class="val">${v.mem_used_mb} / ${v.mem_total_mb} MB</div></div>
      <div class="kpi"><div class="lbl">磁盘占用</div><div class="val">${v.disk_used_gb} / ${v.disk_total_gb} GB</div></div>
      <div class="kpi"><div class="lbl">网速 (↓ / ↑)</div><div class="val">${v.net_rx_kbps} / ${v.net_tx_kbps} <span class="muted">KB/s</span></div></div>
      <div class="kpi"><div class="lbl">Discord 成员</div><div class="val">${s.discord_users_total || 0}</div></div>
      <div class="kpi"><div class="lbl">活跃 Key</div><div class="val">${s.keys_active || 0} / ${s.keys_total || 0}</div></div>
      <div class="kpi"><div class="lbl">今日成功 (PT ${s.pt_date || ''})</div><div class="val">${s.today_success || 0}</div></div>
      <div class="kpi"><div class="lbl">今日异常</div><div class="val">${s.today_errors || 0}</div></div>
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
    if (!mat || !mat.accounts || !mat.accounts.length) {
      tbl.innerHTML = '<tr><td class="muted" style="padding:16px 10px;">暂无 Google 账号数据，请先在左侧「🤖 Google 账号池」添加账号。</td></tr>';
      return;
    }
    if (mat.strategy) document.getElementById('rotatorStrategySel').value = mat.strategy;
    const models = mat.models || [];
    const labels = mat.model_labels || {};
    let html = '<thead><tr><th>账号 / 邮箱</th><th>档位</th><th>状态</th>' +
      models.map(m => `<th>${labels[m] || m}</th>`).join('') + '</tr></thead><tbody>';
    for (const acc of mat.accounts) {
      const stBadge = acc.session_expired ? '<span class="badge b-err">失效</span>' :
                      (!acc.enabled ? '<span class="badge b-warn">停用</span>' : '<span class="badge b-ok">正常</span>');
      const primaryAcc = (acc.email && (!acc.name || acc.name === 'Google')) ? acc.email : (acc.name || acc.email || acc.account_id);
      const subAcc = (acc.email && primaryAcc !== acc.email)
        ? acc.email
        : (acc.email ? `${acc.name || 'Google'} · ${acc.account_id}` : `未检测邮箱 · ${acc.account_id}`);
      html += `<tr><td><b>${primaryAcc}</b><div class="muted">${subAcc}</div></td><td><span class="badge ${String(acc.tier).toLowerCase().includes('ultra') ? 'b-ultra' : 'b-info'}">${acc.tier}</span></td><td>${stBadge}</td>`;
      for (const m of models) {
        const c = (acc.models || {})[m] || {};
        if (c.supported === false) {
          html += `<td><span class="badge b-dim">仅 ${c.required_tier || '高阶'}</span></td>`;
          continue;
        }
        const cls = !c.available ? 'b-err' : (c.remaining_pct < 25 ? 'b-warn' : 'b-ok');
        const txt = c.cooldown_remaining > 0 ? `冷却 ${c.cooldown_remaining}s` : `${c.used || 0}/${c.limit || 0}`;
        const tokLine = c.token_limit > 0 ? `<span class="tok-sub">${fmtTok(c.tokens_used)}/${fmtTok(c.token_limit)}</span>` : '';
        html += `<td><span class="badge ${cls}">${txt}</span>${tokLine}</td>`;
      }
      html += '</tr>';
    }
    html += '</tbody>';
    tbl.innerHTML = html;
  } catch (e) { toast(e.message); }
}
async function saveStrategy() {
  const strategy = document.getElementById('rotatorStrategySel').value;
  try {
    await api('/__zy/admin/rotator/strategy', {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ strategy })
    });
    toast('已切换策略: ' + strategy);
    loadMonitorTab();
  } catch (e) { toast(e.message); }
}

/* ==================== 6/7/8. LOGS, SETTINGS, OPS ==================== */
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
      <td class="muted">${l.error_message || (l.has_payload ? '[已留存]' : '[隐私不留正文]')}</td>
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
  ]) payload[k] = document.getElementById('set_' + k).value;
  const sec = document.getElementById('set_discord_client_secret').value.trim();
  if (sec) payload.discord_client_secret = sec;
  try {
    await api('/__zy/admin/settings', {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload)
    });
    toast('设置已保存');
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
  if (!confirm(`确认重启 ${c}？`)) return;
  try {
    const r = await api('/__zy/admin/ops/restart', {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({ component: c })
    });
    toast(r.message);
  } catch (e) { toast(e.message); }
}
async function importMigration() {
  const fi = document.getElementById('migFileInput');
  if (!fi.files || !fi.files[0]) return toast('请先选择迁移包');
  if (!confirm('导入将覆盖当前数据与账号，确认继续？')) return;
  const fd = new FormData();
  fd.append('file', fi.files[0]);
  try {
    const r = await api('/__zy/admin/backup/import', { method: 'POST', body: fd });
    toast(`导入成功（恢复 ${r.extracted_files} 个文件），请刷新页面`);
  } catch (e) { toast(e.message); }
}

/* ==================== LIVE WEB LOGIN (CDP SCREENCAST) ==================== */
let WL_WS = null;
let WL_AUTO_CAPTURED = false;
const WL_W = 1100, WL_H = 720;

function wlSend(obj) {
  if (WL_WS && WL_WS.readyState === 1) WL_WS.send(JSON.stringify(obj));
}
function wlSendText() {
  const inp = document.getElementById('wlPasteBox');
  const t = inp.value;
  if (!t) return;
  wlSend({ type: 'insertText', text: t });
  inp.value = '';
  document.getElementById('wlCanvas').focus();
}
function wlCanvasCoords(ev) {
  const c = document.getElementById('wlCanvas');
  const rect = c.getBoundingClientRect();
  return {
    x: Math.round(((ev.clientX - rect.left) / rect.width) * WL_W),
    y: Math.round(((ev.clientY - rect.top) / rect.height) * WL_H),
  };
}
function bindWlCanvasEvents() {
  const c = document.getElementById('wlCanvas');
  if (c.dataset.bound) return;
  c.dataset.bound = '1';
  c.addEventListener('mousedown', ev => {
    c.focus();
    const {x, y} = wlCanvasCoords(ev);
    wlSend({ type: 'mouse', eventType: 'mousePressed', x, y, button: ev.button === 2 ? 'right' : 'left', clickCount: ev.detail || 1 });
  });
  c.addEventListener('mouseup', ev => {
    const {x, y} = wlCanvasCoords(ev);
    wlSend({ type: 'mouse', eventType: 'mouseReleased', x, y, button: ev.button === 2 ? 'right' : 'left', clickCount: ev.detail || 1 });
  });
  let lastMove = 0;
  c.addEventListener('mousemove', ev => {
    const now = Date.now();
    if (now - lastMove < 50) return;
    lastMove = now;
    const {x, y} = wlCanvasCoords(ev);
    wlSend({ type: 'mouse', eventType: 'mouseMoved', x, y, button: 'none', clickCount: 0 });
  });
  c.addEventListener('wheel', ev => {
    ev.preventDefault();
    const {x, y} = wlCanvasCoords(ev);
    wlSend({ type: 'mouse', eventType: 'mouseWheel', x, y, deltaX: ev.deltaX, deltaY: ev.deltaY });
  }, { passive: false });
  c.addEventListener('keydown', ev => {
    if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'v') return; // let paste handler fire
    ev.preventDefault();
    if (ev.key.length === 1 && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
      wlSend({ type: 'insertText', text: ev.key });
    } else {
      wlSend({ type: 'key', eventType: 'keyDown', key: ev.key, code: ev.code, keyCode: ev.keyCode });
    }
  });
  c.addEventListener('keyup', ev => {
    if (ev.key.length > 1) {
      wlSend({ type: 'key', eventType: 'keyUp', key: ev.key, code: ev.code, keyCode: ev.keyCode });
    }
  });
  c.addEventListener('paste', ev => {
    const txt = (ev.clipboardData || window.clipboardData).getData('text');
    if (txt) { ev.preventDefault(); wlSend({ type: 'insertText', text: txt }); }
  });
}

async function openWebLogin(useProxy = true) {
  WL_AUTO_CAPTURED = false;
  bindWlCanvasEvents();
  const badge = document.getElementById('wlBadge');
  badge.className = 'badge b-warn';
  badge.textContent = '正在启动官方 Chrome...';
  openModal('modalWebLogin');
  try {
    await api('/__zy/admin/weblogin/start', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ use_proxy: useProxy })
    });
    badge.className = 'badge b-info';
    badge.textContent = '已就绪 · 请在画面中登录 Google';
    const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
    WL_WS = new WebSocket(`${proto}//${location.host}/__zy/admin/weblogin/ws`);
    const ctx = document.getElementById('wlCanvas').getContext('2d');
    WL_WS.onmessage = ev => {
      const m = JSON.parse(ev.data);
      if (m.type === 'frame' && m.data) {
        const img = new Image();
        img.onload = () => ctx.drawImage(img, 0, 0, WL_W, WL_H);
        img.src = 'data:image/jpeg;base64,' + m.data;
      } else if (m.type === 'url' && m.url) {
        document.getElementById('wlUrlBar').value = m.url;
      } else if (m.type === 'cookie_state') {
        if (m.url) document.getElementById('wlUrlBar').value = m.url;
        if (m.ready && !WL_AUTO_CAPTURED) {
          WL_AUTO_CAPTURED = true;
          badge.className = 'badge b-ok';
          badge.textContent = '✅ 已检测到登录态，正在自动抓号入库...';
          captureWebLogin();
        }
      } else if (m.type === 'error') {
        badge.className = 'badge b-err';
        badge.textContent = m.message || '连接中断';
      }
    };
  } catch (e) {
    badge.className = 'badge b-err';
    badge.textContent = '启动失败: ' + e.message;
    toast(e.message);
  }
}

async function captureWebLogin() {
  const btn = document.getElementById('btnWlCapture');
  btn.disabled = true; btn.textContent = '抓取探测中...';
  try {
    const r = await api('/__zy/admin/weblogin/capture', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ name_prefix: 'Google' })
    });
    toast(`🎉 抓取成功！自动入库 ${r.imported_count || 1} 个账号，已释放浏览器内存`);
    await closeWebLogin(false);
    loadAccountsTab();
  } catch (e) {
    WL_AUTO_CAPTURED = false;
    toast(e.message);
  } finally {
    btn.disabled = false; btn.textContent = '✅ 我已登录，立即抓取入库';
  }
}

async function closeWebLogin(callStop = true) {
  if (WL_WS) { try { WL_WS.close(); } catch {} WL_WS = null; }
  closeModal('modalWebLogin');
  if (callStop) {
    try { await api('/__zy/admin/weblogin/stop', { method: 'POST' }); } catch {}
  }
}

/* ==================== VIEWPORT-SAFE FLOATING ? TOOLTIP PORTAL ==================== */
(function initFloatingTooltips() {
  const box = document.getElementById('zyTipBox');
  let activeTip = null;
  function showTip(el) {
    const text = el.getAttribute('data-tip');
    if (!text) return;
    activeTip = el;
    box.textContent = text;
    box.style.left = '0px';
    box.style.top = '0px';
    box.classList.add('show');
    const r = el.getBoundingClientRect();
    const bw = box.offsetWidth;
    const bh = box.offsetHeight;
    const pad = 10;
    // Prefer below if near top edge, otherwise above unless not enough room
    let top = (r.top < bh + 20) ? (r.bottom + 8) : (r.top - bh - 8);
    if (top + bh > window.innerHeight - pad) top = Math.max(pad, r.top - bh - 8);
    if (top < pad) top = pad;
    let left = r.left + (r.width / 2) - (bw / 2);
    if (left < pad) left = pad;
    if (left + bw > window.innerWidth - pad) left = Math.max(pad, window.innerWidth - bw - pad);
    box.style.left = Math.round(left) + 'px';
    box.style.top = Math.round(top) + 'px';
  }
  function hideTip() {
    activeTip = null;
    box.classList.remove('show');
    box.style.left = '-9999px';
    box.style.top = '-9999px';
  }
  document.addEventListener('mouseover', e => {
    const t = e.target && e.target.closest ? e.target.closest('.tip[data-tip]') : null;
    if (t) showTip(t);
  });
  document.addEventListener('mouseout', e => {
    if (activeTip && (!e.relatedTarget || !activeTip.contains(e.relatedTarget))) hideTip();
  });
  document.addEventListener('focusin', e => {
    const t = e.target && e.target.closest ? e.target.closest('.tip[data-tip]') : null;
    if (t) showTip(t);
  });
  document.addEventListener('focusout', e => {
    if (activeTip) hideTip();
  });
  window.addEventListener('scroll', hideTip, true);
})();

initCsrf().then(loadAccountsTab);
</script>
</body>
</html>
"""
