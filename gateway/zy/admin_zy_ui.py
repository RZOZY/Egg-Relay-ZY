"""雲妈小锅饭 Unified Admin Console UI (GGGateway Accounts/Dashboard minimalist pale-teal style + 3-mode theme).

Design principles:
- Single unified console (absorbs independent upstreams CRUD; eliminates split-brain dual admin UI).
- Authentic GGGateway patterns: Pool Summary GatewayCard + PoolHealth multi-segment bar,
  AccountCard grid with Pill Switches & recessed copyable email bars, centered EmptyState,
  6px tonal badges, DotStatusText, and tabular numerals.
- Strictly 3 theme modes (`浅色` / `深色` / `跟随系统`) shared via `ui_theme.py`.
"""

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

ADMIN_ZY_HTML = (
    r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>雲妈小锅饭 · 管理控制台</title>
__FAVICON_LINK_HTML__
__THEME_BOOT_SCRIPT__
<style>
__THEME_SHARED_CSS__

  body { display: flex; min-height: 100vh; font-size: 14px; }

  /* Sidebar Rail */
  nav.sidebar {
    width: 242px; flex-shrink: 0; background: var(--side); border-right: 1px solid var(--border);
    padding: 16px 12px; display: flex; flex-direction: column; gap: 3px;
    position: sticky; top: 0; height: 100vh; overflow-y: auto;
  }
  .logo-bar {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 4px 8px 14px; border-bottom: 1px solid var(--border); margin-bottom: 6px;
  }
  .logo-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .logo-text { font-size: 1rem; font-weight: 700; letter-spacing: -0.01em; white-space: nowrap; }
  .nav-group {
    font-size: 0.72rem; font-weight: 600; letter-spacing: 0.04em;
    color: var(--muted); padding: 11px 10px 4px;
  }
  .nav-btn {
    appearance: none; width: 100%; text-align: left;
    background: transparent; border: 1px solid transparent; color: var(--muted);
    padding: 8.5px 11px; border-radius: 10px; cursor: pointer;
    font-size: 0.87rem; font-weight: 500;
    display: flex; align-items: center; gap: 9px;
    transition: background .14s ease, color .14s ease, border-color .14s ease;
    text-decoration: none;
  }
  .nav-btn svg {
    width: 16px; height: 16px; stroke: currentColor; fill: none;
    stroke-width: 1.75; stroke-linecap: round; stroke-linejoin: round; flex-shrink: 0;
  }
  .nav-btn:hover { background: var(--surface-high); color: var(--text); }
  .nav-btn.active {
    background: var(--primary-soft); color: var(--primary-ink);
    border-color: var(--primary-border); font-weight: 600;
  }
  .side-foot {
    margin-top: auto; padding-top: 12px; border-top: 1px solid var(--border);
    display: flex; flex-direction: column; gap: 6px;
  }
  .side-foot .theme-seg { width: 100%; justify-content: space-between; }
  .side-foot .theme-seg button { flex: 1; justify-content: center; padding: 6px 4px; }

  /* Main Content Area */
  main { flex: 1; min-width: 0; padding: 24px 28px 48px; max-width: 1440px; }
  .mobile-top { display: none; }
  .panel { display: none; }
  .panel.active { display: block; }

  .page-head {
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;
    gap: 12px; margin-bottom: 16px;
  }
  .page-head h2 {
    margin: 0; font-size: 1.18rem; font-weight: 700; letter-spacing: -0.01em;
    display: flex; align-items: center; gap: 8px;
  }
  .card h3 {
    margin: 0 0 13px; font-size: 0.94rem; font-weight: 600;
    display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
  }
  .h-title { display: inline-flex; align-items: center; gap: 6px; }

  /* Grids & Recessed KPI Tiles */
  .grid-4 { display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 11px; margin-bottom: 14px; }
  .grid-3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 11px; }
  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 13px; }
  .kpi {
    background: var(--surface-low); border: 1px solid var(--border);
    border-radius: 12px; padding: 12px 14px;
  }
  .kpi.surface { background: var(--surface); box-shadow: var(--shadow-card); }
  .kpi .lbl { color: var(--muted); font-size: 0.78rem; font-weight: 500; display: flex; align-items: center; gap: 5px; }
  .kpi .val { font-size: 1.24rem; font-weight: 700; margin-top: 5px; font-variant-numeric: tabular-nums; }

  label.fld {
    display: flex; align-items: center; gap: 5px;
    font-size: 0.8rem; font-weight: 500; color: var(--muted); margin-bottom: 5px;
  }
  .row-flex { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .tok-sub { display: block; font-size: 0.72rem; color: var(--muted); margin-top: 2px; font-variant-numeric: tabular-nums; }

  /* GGGateway FunctionChoices Action Tiles */
  .hero-actions { display: grid; grid-template-columns: repeat(auto-fit, minmax(270px, 1fr)); gap: 12px; margin-bottom: 14px; }
  .hero-tile {
    background: var(--surface); border: 1px solid var(--border); border-radius: 15px; padding: 16px 18px;
    box-shadow: var(--shadow-card);
    display: flex; flex-direction: column; justify-content: space-between; gap: 12px;
  }
  .hero-tile.recommended {
    background: linear-gradient(180deg, var(--primary-soft), var(--surface) 78%);
    border-color: var(--primary-border);
  }
  .hero-tile strong { font-size: 0.92rem; font-weight: 600; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }

  /* GGGateway AccountCard Grid (Accounts.kt) */
  .acc-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); gap: 12px; }
  .acc-card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
    padding: 15px 16px; box-shadow: var(--shadow-card);
    display: flex; flex-direction: column; gap: 10px;
  }
  .acc-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .acc-id-row { display: flex; align-items: center; gap: 7px; min-width: 0; }
  .acc-idx {
    width: 22px; height: 22px; border-radius: 7px; background: var(--surface-high);
    color: var(--muted); font-size: 0.74rem; font-weight: 700;
    display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0;
  }
  .acc-title { font-weight: 600; font-size: 0.94rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .email-pill {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    background: var(--surface-low); border: 1px solid var(--border);
    border-radius: 9px; padding: 7px 10px; font-size: 0.81rem; color: var(--muted);
  }
  .email-pill svg { width: 14px; height: 14px; stroke: currentColor; fill: none; stroke-width: 1.75; flex-shrink: 0; }
  .email-pill .em-txt { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--text); }
  .icon-btn {
    appearance: none; border: 0; background: transparent; color: var(--muted);
    padding: 3px 5px; border-radius: 6px; cursor: pointer; display: inline-flex; align-items: center;
  }
  .icon-btn:hover { background: var(--surface-high); color: var(--text); }
  .usage-strip {
    flex: 1; display: flex; align-items: center; justify-content: space-between; gap: 8px;
    background: var(--surface-low); border-radius: 9px; padding: 6.5px 10px;
    font-size: 0.79rem;
  }

  /* Divided List Rows (Independent Upstreams) */
  .up-row {
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    padding: 12px 2px; border-bottom: 1px solid var(--border);
  }
  .up-row:last-child { border-bottom: 0; padding-bottom: 2px; }
  .up-row:first-child { padding-top: 2px; }

  /* Clean Hairline Tables */
  table { width: 100%; border-collapse: collapse; font-size: 0.83rem; font-variant-numeric: tabular-nums; }
  th, td { text-align: left; padding: 10px 10px; border-bottom: 1px solid var(--border); vertical-align: middle; }
  tbody tr:last-child td { border-bottom: none; }
  tbody tr:hover td { background: var(--surface-low); }
  th { color: var(--muted); font-weight: 600; font-size: 0.77rem; white-space: nowrap; }

  /* Modals */
  .modal-bg {
    position: fixed; inset: 0; background: var(--backdrop); backdrop-filter: blur(3px);
    display: none; align-items: center; justify-content: center; padding: 16px; z-index: 300;
  }
  .modal-bg.open { display: flex; }
  .modal {
    width: 100%; max-width: 560px; background: var(--surface); border: 1px solid var(--border-strong);
    border-radius: 16px; padding: 20px 22px; box-shadow: var(--shadow-pop);
  }
  .modal h3 { margin: 0 0 14px; font-size: 1rem; display: flex; justify-content: space-between; align-items: center; }

  pre.logbox {
    background: var(--surface-low); border: 1px solid var(--border); border-radius: 12px; padding: 13px;
    max-height: 390px; overflow: auto; font-size: 0.78rem; line-height: 1.55;
    color: var(--text); white-space: pre-wrap; margin: 0;
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  }

  @media (max-width: 880px) {
    body { flex-direction: column; }
    .mobile-top {
      display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
      padding: 10px 14px; background: var(--side); border-bottom: 1px solid var(--border);
    }
    nav.sidebar {
      width: 100%; height: auto; position: static; flex-direction: row; overflow-x: auto;
      padding: 8px 12px; border-right: none; border-bottom: 1px solid var(--border); gap: 6px;
    }
    .logo-bar, .nav-group, .side-foot { display: none; }
    .nav-btn { width: auto; white-space: nowrap; padding: 7px 11px; }
    main { padding: 16px 14px 40px; }
  }
</style>
</head>
<body>
<div class="mobile-top">
  <div class="logo-left">
    __BRAND_CAT_HTML__
    <span class="logo-text">雲妈小锅饭</span>
  </div>
  __THEME_SWITCHER_HTML__
</div>

<nav class="sidebar" aria-label="主导航">
  <div class="logo-bar">
    <div class="logo-left">
      __BRAND_CAT_HTML__
      <div>
        <div class="logo-text">雲妈小锅饭</div>
        <div class="muted" style="font-size:0.72rem;">管理控制台</div>
      </div>
    </div>
  </div>

  <div class="nav-group">日常管理</div>
  <button class="nav-btn active" id="nav-accounts" onclick="showTab('accounts', this)">
    <svg viewBox="0 0 24 24"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
    <span>Google 账号池</span>
  </button>
  <button class="nav-btn" id="nav-keys" onclick="showTab('keys', this)">
    <svg viewBox="0 0 24 24"><circle cx="7.5" cy="15.5" r="5.5"/><path d="m21 2-9.6 9.6"/><path d="m15.5 7.5 3 3L22 7l-3-3"/></svg>
    <span>群友与分 Key</span>
  </button>
  <button class="nav-btn" id="nav-models" onclick="showTab('models', this)">
    <svg viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v2M15 2v2M9 20v2M15 20v2M20 9h2M20 14h2M2 9h2M2 14h2"/></svg>
    <span>模型与订阅表</span>
  </button>
  <button class="nav-btn" id="nav-mihomo" onclick="showTab('mihomo', this)">
    <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>
    <span>500G 出口代理</span>
  </button>

  <div class="nav-group">监控与运维</div>
  <button class="nav-btn" id="nav-monitor" onclick="showTab('monitor', this)">
    <svg viewBox="0 0 24 24"><path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/></svg>
    <span>VPS 与号池监控</span>
  </button>
  <button class="nav-btn" id="nav-logs" onclick="showTab('logs', this)">
    <svg viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M16 13H8M16 17H8M10 9H8"/></svg>
    <span>隐私调用日志</span>
  </button>
  <button class="nav-btn" id="nav-settings" onclick="showTab('settings', this)">
    <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
    <span>站点与 Discord</span>
  </button>
  <button class="nav-btn" id="nav-ops" onclick="showTab('ops', this)">
    <svg viewBox="0 0 24 24"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
    <span>迁机与服务日志</span>
  </button>

  <div class="side-foot">
    __THEME_SWITCHER_HTML__
    <a class="nav-btn" href="/portal" target="_blank">
      <svg viewBox="0 0 24 24"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>
      <span>打开小锅饭门户</span>
    </a>
    <button class="nav-btn" onclick="logoutAdmin()">
      <svg viewBox="0 0 24 24"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>
      <span>退出登录</span>
    </button>
  </div>
</nav>

<main>
  <!-- ==================== 1. GOOGLE 账号池 (GGGateway AccountsScreen 范式) ==================== -->
  <section id="tab-accounts" class="panel active">
    <div class="page-head">
      <h2>
        Google 账号池
        <span class="tip" tabindex="0" data-tip="推荐使用「本地官登一键抓号」：在你本机正版 Chrome/Edge 打开官方 AI Studio 登录，0 延迟、原生支持 YubiKey/Passkey、零异地风控；登完自动提取全部 HttpOnly Cookie 加密同步入库并识别 Pro/Ultra 档位。">?</span>
      </h2>
      <div class="row-flex">
        <a class="btn btn-primary" href="/__zy/admin/accounts/local-login-bat" onclick="toast('已生成 10 分钟一次性安全登录脚本，双击运行即可')">本地官登一键抓号 (.bat)</a>
        <button class="btn btn-ghost" onclick="openModal('modalImportAcc')">粘贴 Cookie</button>
        <button class="btn btn-ghost" onclick="loadAccountsTab()">刷新</button>
      </div>
    </div>

    <!-- GGGateway Accounts 顶部号池健康总卡 -->
    <div class="card">
      <div class="row-flex" style="justify-content:space-between; align-items:center;">
        <div style="display:flex; align-items:baseline; gap:8px;">
          <span class="tnum" style="font-size:1.55rem; font-weight:700;" id="accAvailHero">0</span>
          <span class="muted tnum" id="accTotalHero">/ 0 可参与调度</span>
        </div>
        <button class="sec-link" type="button" onclick="showTab('monitor', document.getElementById('nav-monitor'))">
          <span class="tnum" id="accTodayHero" style="margin-right:4px;">今日 0 次</span> · 查看全池额度 ›
        </button>
      </div>
      <div class="pool-bar" id="accPoolBar" style="margin-top:11px;">
        <div class="pool-seg" style="width:100%; background:var(--track);"></div>
      </div>
    </div>

    <div class="sec-head">
      <span class="sec-title">添加账号</span>
    </div>
    <div class="hero-actions">
      <div class="hero-tile recommended">
        <div>
          <strong>
            <span>方式一：本地官方 AI Studio 登录自动抓号</span>
            <span class="badge b-primary">推荐</span>
            <span class="tip" tabindex="0" data-tip="使用本机正版 Chrome/Edge 直连 Google AI Studio（支持 YubiKey/Passkey，无异地风控），无需装插件或手抠 F12。脚本内置 10 分钟一次性安全令牌，登完自动同步回 VPS。">?</span>
          </strong>
          <div class="muted" style="margin-top:4px;">原生支持 YubiKey / Passkey · 登完电脑关机照常 24h 托管</div>
        </div>
        <div class="row-flex">
          <a class="btn btn-primary btn-sm" href="/__zy/admin/accounts/local-login-bat" onclick="toast('下载完成，双击 egg-relay-local-login.bat 登录即可')">下载本地官登器 (.bat)</a>
          <button class="btn btn-ghost btn-sm" onclick="openModal('modalLocalGuide')">使用说明</button>
        </div>
      </div>

      <div class="hero-tile">
        <div>
          <strong>
            <span>备用方式：浏览器插件 / 粘贴 Cookie / 远程应急</span>
            <span class="tip" tabindex="0" data-tip="日常优先使用方式一。若在手机端应急维护可使用「远程登录」，或通过浏览器扩展与粘贴 Cookie JSON 导入。">?</span>
          </strong>
          <div class="muted" style="margin-top:4px;">适用于多环境批量导入或无桌面端应急维护</div>
        </div>
        <div class="row-flex">
          <a class="btn btn-tonal btn-sm" href="/__zy/admin/extension/download">下载浏览器插件</a>
          <button class="btn btn-ghost btn-sm" onclick="openModal('modalImportAcc')">粘贴 Cookie</button>
          <button class="btn btn-ghost btn-sm" onclick="openWebLogin(true)">远程应急登录</button>
        </div>
      </div>
    </div>

    <div class="sec-head">
      <span class="sec-title">已入库账号 <span class="tip" tabindex="0" data-tip="支持混合放入 Pro 与 Ultra 账号。默认按 quota_balanced 策略对每个模型按剩余比例均衡调度，单模型 429 仅冷却该模型。">?</span></span>
      <span class="muted tnum" id="accCountLabel"></span>
    </div>
    <div id="accountsContainer"></div>
  </section>

  <!-- ==================== 2. 群友与分 KEY ==================== -->
  <section id="tab-keys" class="panel">
    <div class="page-head">
      <h2>
        群友与分 Key
        <span class="tip" tabindex="0" data-tip="仅 HTTP 200 成功响应扣 1 次，失败或中断不扣次；并发受事务锁保护不超发。群友默认开启隐私隔离（不落盘聊天内容）。">?</span>
      </h2>
      <div class="row-flex">
        <button class="btn btn-primary" onclick="openModal('modalNewKey')">签发手工 Key</button>
        <button class="btn btn-ghost" onclick="loadKeysTab()">刷新</button>
      </div>
    </div>

    <div class="card">
      <h3>
        <span class="h-title">Discord 社区成员 <span class="tip" tabindex="0" data-tip="1 个 Discord 账号绑定 1 份每日额度账本；群友自助重置 Key 后旧 Key 立即失效，今日已用次数保留。">?</span></span>
      </h3>
      <div style="overflow-x:auto;"><table id="dcUsersTable"></table></div>
    </div>

    <div class="card">
      <h3>
        <span class="h-title">全站 API Key 列表 <span class="tip" tabindex="0" data-tip="可直接拨动开关启停任意 Key，或切换单 Key 隐私隔离状态。">?</span></span>
      </h3>
      <div style="overflow-x:auto;"><table id="allKeysTable"></table></div>
    </div>
  </section>

  <!-- ==================== 3. 模型、配额与独立上游 ==================== -->
  <section id="tab-models" class="panel">
    <div class="page-head">
      <h2>
        模型配额与订阅规则
        <span class="tip" tabindex="0" data-tip="先对照上方 Google AI Studio 实时同步的模型权限、次数与 Token 上限参考表，再在下方调整群友每日公益默认配额与独立赠金上游。">?</span>
      </h2>
      <button class="btn btn-tonal" onclick="loadModelsTab()">同步实时模型</button>
    </div>

    <div class="card">
      <h3>
        <span class="h-title">Google AI Studio 实时模型与订阅档位参考表 <span class="tip" tabindex="0" data-tip="自动对齐已入库账号从 Google AI Studio ListModels 拉取的真实在线模型（已剔除下线的 4A/Argon），展示各档位每日次数与 Token 上限。">?</span></span>
        <span class="badge b-primary" id="liveModelCountBadge">正在同步...</span>
      </h3>
      <div style="overflow-x:auto;"><table id="tierRefTable"></table></div>
    </div>

    <div class="card">
      <h3>
        <span class="h-title">小锅饭每日默认配额桶 <span class="tip" tabindex="0" data-tip="默认 4C / 4N / 4H / 3.1-Pro 各 25 次，Flash / Flash-Lite / Gemma 各 50 次，Nano Banana 生图 10 次。修改后即时生效。">?</span></span>
        <button class="btn btn-tonal btn-sm" onclick="openModal('modalBucket')">新增 / 编辑模型桶</button>
      </h3>
      <div class="grid-4" id="bucketsGrid" style="margin-bottom:0;"></div>
    </div>

    <!-- 原生收编：外部 API / 赠金独立上游（无需再跳第二套后台） -->
    <div class="card">
      <h3>
        <span class="h-title">外部 API / 赠金独立上游 <span class="tip" tabindex="0" data-tip="接入 Google Cloud 赠金、官方 Gemini API Key 或任何 OpenAI 兼容中转上游。设置前缀（如 bonus-）后，群友请求 bonus-模型名 即可自动路由到该上游，与个人账号池无缝并存。">?</span></span>
        <button class="btn btn-tonal btn-sm" onclick="openUpstreamModal()">新增独立上游</button>
      </h3>
      <div id="upstreamsBox" class="muted">加载中...</div>
    </div>
  </section>

  <!-- ==================== 4. 500G 出口代理 ==================== -->
  <section id="tab-mihomo" class="panel">
    <div class="page-head">
      <h2>
        500G 出口代理（Mihomo）
        <span class="tip" tabindex="0" data-tip="严格绑定 127.0.0.1 且 allow-lan: false，对外零开放，遵守 Altare 禁止公开代理条款；仅服务本机 aistudio-api 访问 Google。">?</span>
      </h2>
      <button class="btn btn-ghost" onclick="loadMihomoTab()">刷新</button>
    </div>

    <div class="card">
      <h3>导入 Clash YAML 订阅</h3>
      <div class="row-flex">
        <input id="mihomoSubUrl" placeholder="粘贴 500G 订阅 Clash / Mihomo YAML 链接..." style="flex:1;" />
        <button class="btn btn-primary" onclick="importMihomoSub()">拉取并热重载</button>
        <button class="btn btn-tonal" onclick="testMihomoDelays()">测 Google 延迟</button>
      </div>
      <div class="muted tnum" id="mihomoStatusLine" style="margin-top:10px;"></div>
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
        VPS 与号池监控
        <span class="tip" tabindex="0" data-tip="纯监控视图：实时展示 VPS 硬件资源、四大核心进程在线状态，以及全部账号在全系列 Google 模型上的次数与 Token 双维度均衡矩阵。">?</span>
      </h2>
      <button class="btn btn-ghost" onclick="loadMonitorTab()">刷新数据</button>
    </div>

    <div class="grid-4" id="vpsKpis"></div>

    <div class="card">
      <h3>组件运行状态</h3>
      <div class="grid-4" id="svcHealth" style="margin-bottom:0;"></div>
    </div>

    <div class="card">
      <h3>
        <span class="h-title">
          账号 × 全系列模型 双维度均衡矩阵
          <span class="tip" tabindex="0" data-tip="每格同时显示「已用/上限次数」与「已用/上限 Token」。标灰「仅 Ultra / 仅 Pro」代表该账号订阅档位不支持此模型，自动跳过不误派。">?</span>
        </span>
        <div class="row-flex">
          <select id="rotatorStrategySel" style="width:auto;">
            <option value="quota_balanced">比例均衡 quota_balanced（推荐）</option>
            <option value="per_model_round_robin">分模型轮询 per_model_round_robin</option>
            <option value="least_used">最少使用 least_used</option>
            <option value="sticky">粘性优先 sticky</option>
          </select>
          <button class="btn btn-tonal btn-sm" onclick="saveStrategy()">切换策略</button>
        </div>
      </h3>
      <div style="overflow-x:auto;"><table id="matrixTable"></table></div>
    </div>
  </section>

  <!-- ==================== 6. 隐私调用日志 ==================== -->
  <section id="tab-logs" class="panel">
    <div class="page-head">
      <h2>
        隐私调用日志
        <span class="tip" tabindex="0" data-tip="默认仅记录时间、Key、协议、模型、状态码、耗时与 Token 统计，不落盘群友对话正文。">?</span>
      </h2>
      <div class="row-flex">
        <input id="logSearch" placeholder="按 Key / 模型 / 状态搜索..." style="width:230px;" onkeydown="if(event.key==='Enter')loadLogsTab()" />
        <button class="btn btn-tonal" onclick="loadLogsTab()">搜索</button>
      </div>
    </div>
    <div class="card">
      <div style="overflow-x:auto;"><table id="logsTable"></table></div>
    </div>
  </section>

  <!-- ==================== 7. 站点与 DISCORD 配置 ==================== -->
  <section id="tab-settings" class="panel">
    <div class="page-head">
      <h2>站点与 Discord 配置</h2>
      <button class="btn btn-primary" onclick="saveSettings()">保存全部设置</button>
    </div>
    <div class="card">
      <div class="grid-2">
        <div>
          <label class="fld">站点名称</label>
          <input id="set_site_title" />
        </div>
        <div>
          <label class="fld">公网域名 Base URL <span class="tip" tabindex="0" data-tip="绑定固定域名后填写（如 https://yunma.yourdomain.me）；留空则自动沿用当前访问地址。">?</span></label>
          <input id="set_public_base_url" placeholder="https://yunma.yourdomain.me" />
        </div>
        <div>
          <label class="fld">Discord Client ID <span class="tip" tabindex="0" data-tip="在 Discord Developer Portal 创建 Application -> OAuth2 复制 Client ID，无需拉 Bot 进群。">?</span></label>
          <input id="set_discord_client_id" />
        </div>
        <div>
          <label class="fld">Discord Client Secret <span class="tip" tabindex="0" data-tip="出于安全不回显明文，留空代表保持已保存的 Secret 不变。">?</span></label>
          <input id="set_discord_client_secret" type="password" placeholder="留空不修改" />
        </div>
        <div>
          <label class="fld">目标服务器 Guild ID <span class="tip" tabindex="0" data-tip="如类脑服务器 ID；多个服务器以英文逗号分隔。开启 Discord 开发者模式右键服务器图标可复制 ID。">?</span></label>
          <input id="set_discord_allowed_guild_ids" />
        </div>
        <div>
          <label class="fld">目标服务器展示名称</label>
          <input id="set_discord_guild_name" />
        </div>
        <div>
          <label class="fld">Discord Redirect URI <span class="tip" tabindex="0" data-tip="留空自动拼为 当前域名/auth/discord/callback，需与 Discord 后台 Redirects 一致。">?</span></label>
          <input id="set_discord_redirect_uri" />
        </div>
        <div>
          <label class="fld">社区服务器邀请链接（选填）</label>
          <input id="set_discord_guild_invite_url" />
        </div>
        <div>
          <label class="fld">Discord 核验模式 <span class="tip" tabindex="0" data-tip="默认纯 OAuth2 成员核验（零 Bot 权限）；已预留 Bot Role 身份组分档扩展接口。">?</span></label>
          <select id="set_discord_auth_mode">
            <option value="oauth_guild">纯 OAuth2 服务器成员核验（推荐）</option>
            <option value="bot_role">Bot 身份组分档（预留）</option>
          </select>
        </div>
        <div>
          <label class="fld">全局隐私正文开关 <span class="tip" tabindex="0" data-tip="建议保持 0（关闭），仅排障时临时打开并配合单 Key 开关使用。">?</span></label>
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

  <!-- ==================== 8. 迁机 & 服务日志 ==================== -->
  <section id="tab-ops" class="panel">
    <div class="page-head">
      <h2>
        迁机与服务日志
        <span class="tip" tabindex="0" data-tip="一键打包 SQLite 热备、Google 账号 Cookie 与 Mihomo 配置。迁往新 VPS 时导入此包并复用同一 Cloudflare Tunnel Token，域名与群友 Key 零变化。">?</span>
      </h2>
    </div>
    <div class="card">
      <h3>一键无痛迁机包</h3>
      <div class="row-flex">
        <a class="btn btn-primary" href="/__zy/admin/backup/export">导出迁移包 (.tar.gz)</a>
        <input type="file" id="migFileInput" accept=".tar.gz,.tgz" style="width:260px;" />
        <button class="btn btn-tonal" onclick="importMigration()">导入迁移包</button>
      </div>
    </div>
    <div class="card">
      <h3>
        <span>组件运行日志</span>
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
<div class="modal-bg" id="modalWebLogin">
  <div class="modal" style="max-width: 1140px; padding: 14px 16px;">
    <div class="row-flex" style="justify-content: space-between; margin-bottom: 10px;">
      <div class="row-flex">
        <b>官方 Google AI Studio 远程应急登录</b>
        <span class="badge b-warn" id="wlBadge">正在启动浏览器...</span>
      </div>
      <div class="row-flex">
        <button class="btn btn-ghost btn-sm" onclick="wlSend({type:'back'})">← 后退</button>
        <button class="btn btn-ghost btn-sm" onclick="wlSend({type:'reload'})">↻ 刷新</button>
        <button class="btn btn-primary btn-sm" id="btnWlCapture" onclick="captureWebLogin()">我已登录，立即抓取入库</button>
        <button class="btn btn-red btn-sm" onclick="closeWebLogin()">关闭</button>
      </div>
    </div>
    <div class="row-flex" style="margin-bottom: 8px;">
      <input id="wlUrlBar" value="https://aistudio.google.com/" style="flex:1; font-size:0.8rem; padding:6px 10px;"
        onkeydown="if(event.key==='Enter')wlSend({type:'navigate', url:this.value})" />
      <input id="wlPasteBox" placeholder="快速输入/粘贴邮箱、密码或验证码，按回车发送" style="width:310px; font-size:0.8rem; padding:6px 10px;"
        onkeydown="if(event.key==='Enter'){wlSendText();}" />
      <button class="btn btn-ghost btn-sm" onclick="wlSendText()">发送文本</button>
    </div>
    <div style="background:#000; border:1px solid var(--border); border-radius:11px; overflow:hidden; position:relative; text-align:center;">
      <canvas id="wlCanvas" width="1100" height="720" tabindex="0"
        style="width:100%; max-height:70vh; aspect-ratio:1100/720; display:block; cursor:pointer; outline:none;"></canvas>
    </div>
  </div>
</div>

<div class="modal-bg" id="modalLocalGuide" onclick="if(event.target===this)closeModal('modalLocalGuide')">
  <div class="modal">
    <h3><span>本地官方 AI Studio 登录同步（2 步完成）</span><button class="btn btn-ghost btn-sm" onclick="closeModal('modalLocalGuide')">✕</button></h3>
    <ol style="padding-left:18px; line-height:1.85; font-size:0.88rem;">
      <li>点击<b>「下载本地官登器 (.bat)」</b>并<b>双击运行</b>（纯 Windows 原生能力，免装依赖与扩展）。</li>
      <li>自动唤起本机正版 Chrome / Edge 打开官方 <code>aistudio.google.com</code>，使用你的 <b>YubiKey / Passkey / Google 账号</b>正常登录。</li>
      <li>进入 AI Studio 主界面后自动提取全部 <code>HttpOnly</code> Cookie、识别 Pro/Ultra 档位并加密同步至 VPS，<b>之后本地电脑关机照常 24h 运行</b>。</li>
    </ol>
    <div class="row-flex" style="justify-content:flex-end; margin-top:12px;">
      <a class="btn btn-primary btn-sm" href="/__zy/admin/accounts/local-login-bat" onclick="closeModal('modalLocalGuide');toast('已下载，双击运行即可')">立即下载 (.bat)</a>
    </div>
  </div>
</div>

<div class="modal-bg" id="modalImportAcc" onclick="if(event.target===this)closeModal('modalImportAcc')">
  <div class="modal">
    <h3><span>导入 Google 账号（自动探测多号与档位）</span><button class="btn btn-ghost btn-sm" onclick="closeModal('modalImportAcc')">✕</button></h3>
    <div style="margin-bottom:10px;">
      <label class="fld">账号备注前缀</label>
      <input id="impAccPrefix" value="Google" />
    </div>
    <div>
      <label class="fld">Cookie 内容 <span class="tip" tabindex="0" data-tip="粘贴插件复制的 Cookie JSON、Cookie-Editor JSON 或原始 Cookie 请求头，后端自动探测 u/0, u/1... 并识别 Pro/Ultra 档位。">?</span></label>
      <textarea id="impAccCookies" rows="6" class="mono" placeholder="粘贴 Cookie JSON 或 Cookie 字符串..."></textarea>
    </div>
    <div class="row-flex" style="justify-content:flex-end; margin-top:14px;">
      <button class="btn btn-ghost" onclick="closeModal('modalImportAcc')">取消</button>
      <button class="btn btn-primary" id="btnDoImportAcc" onclick="doImportAccounts()">开始探测并导入</button>
    </div>
  </div>
</div>

<div class="modal-bg" id="modalNewKey" onclick="if(event.target===this)closeModal('modalNewKey')">
  <div class="modal">
    <h3><span>签发手工独立 Key</span><button class="btn btn-ghost btn-sm" onclick="closeModal('modalNewKey')">✕</button></h3>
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
      <button class="btn btn-primary" onclick="createManualKey()">创建并复制 Key</button>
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
      <button class="btn btn-primary" onclick="saveUserQuota()">保存覆写</button>
    </div>
  </div>
</div>

<div class="modal-bg" id="modalBucket" onclick="if(event.target===this)closeModal('modalBucket')">
  <div class="modal">
    <h3><span>编辑模型配额桶</span><button class="btn btn-ghost btn-sm" onclick="closeModal('modalBucket')">✕</button></h3>
    <div class="grid-2" style="gap:10px;">
      <div><label class="fld">桶 ID（如 4C / 3.8-Flash）</label><input id="bkId" /></div>
      <div><label class="fld">展示名称</label><input id="bkName" /></div>
      <div><label class="fld">每日默认额度（0=关闭, -1=不限）</label><input id="bkLimit" type="number" value="25" /></div>
      <div><label class="fld">匹配关键词（逗号分隔）</label><input id="bkPatterns" /></div>
    </div>
    <div class="row-flex" style="justify-content:flex-end; margin-top:14px;">
      <button class="btn btn-ghost" onclick="closeModal('modalBucket')">取消</button>
      <button class="btn btn-primary" onclick="saveBucket()">保存</button>
    </div>
  </div>
</div>

<div class="modal-bg" id="modalUpstream" onclick="if(event.target===this)closeModal('modalUpstream')">
  <div class="modal">
    <h3><span id="upModalTitle">新增外部 API / 赠金独立上游</span><button class="btn btn-ghost btn-sm" onclick="closeModal('modalUpstream')">✕</button></h3>
    <input type="hidden" id="upId" />
    <div class="grid-2" style="gap:10px;">
      <div><label class="fld">上游名称</label><input id="upName" placeholder="如 GCP 赠金池" /></div>
      <div><label class="fld">模型路由前缀 <span class="tip" tabindex="0" data-tip="例如填 bonus-，则下游请求 bonus-gemini-2.5-pro 时会自动剥离前缀转发至该上游。">?</span></label><input id="upPrefix" class="mono" placeholder="如 bonus-" /></div>
      <div style="grid-column: 1 / -1;"><label class="fld">接口 Base URL（OpenAI 兼容 `/v1` 地址）</label><input id="upBaseUrl" class="mono" placeholder="https://generativelanguage.googleapis.com/v1beta/openai" /></div>
      <div><label class="fld">API Key</label><input id="upApiKey" type="password" class="mono" placeholder="sk-... 或 AIza..." /></div>
      <div><label class="fld">最大并发数</label><input id="upMaxConc" type="number" min="1" value="4" /></div>
    </div>
    <div class="row-flex" style="justify-content:flex-end; margin-top:14px;">
      <button class="btn btn-ghost" onclick="closeModal('modalUpstream')">取消</button>
      <button class="btn btn-primary" onclick="saveUpstream()">保存上游</button>
    </div>
  </div>
</div>

<div class="toast" id="toast"></div>
<div id="zyTipBox" role="tooltip"></div>

<script>
__THEME_WIDGET_JS__

let CSRF = '';
async function api(url, opts = {}) {
  opts.headers = Object.assign({}, opts.headers || {});
  if (CSRF) opts.headers['X-CSRF-Token'] = CSRF;
  const r = await fetch(url, opts);
  const ct = r.headers.get('content-type') || '';
  const data = ct.includes('application/json') ? await r.json() : await r.text();
  if (!r.ok) throw new Error((data && (data.detail || data.message || (data.error && data.error.message) || data.error)) || `HTTP ${r.status}`);
  return data;
}
function toast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg; el.classList.add('show');
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.remove('show'), 2500);
}
function openModal(id) { document.getElementById(id).classList.add('open'); }
function closeModal(id) { document.getElementById(id).classList.remove('open'); }
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') {
    const open = Array.from(document.querySelectorAll('.modal-bg.open'));
    const top = open[open.length - 1];
    if (top && top.id !== 'modalWebLogin') top.classList.remove('open');
  }
});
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
window._UPSTREAMS = [];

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

/* ==================== 1. ACCOUNTS (GGGateway Accounts.kt Card Pattern) ==================== */
async function loadAccountsTab() {
  try {
    const d = await api('/__zy/admin/accounts');
    const accs = d.accounts || [];
    const total = accs.length;
    const okCount = accs.filter(a => a.enabled && !a.session_expired).length;
    const warnCount = accs.filter(a => !a.enabled && !a.session_expired).length;
    const errCount = accs.filter(a => a.session_expired).length;
    const todayCalls = accs.reduce((sum, a) => sum + Number(a.today_total_requests || 0), 0);

    document.getElementById('accAvailHero').textContent = String(okCount);
    document.getElementById('accTotalHero').textContent = `/ ${total} 可参与调度`;
    document.getElementById('accTodayHero').textContent = `今日 ${todayCalls} 次`;
    document.getElementById('accCountLabel').textContent = `共 ${total} 个账号`;

    const bar = document.getElementById('accPoolBar');
    if (!total) {
      bar.innerHTML = '<div class="pool-seg" style="width:100%; background:var(--track);"></div>';
    } else {
      const segs = [];
      if (okCount) segs.push(`<div class="pool-seg" style="width:${(okCount/total)*100}%; background:var(--ok);"></div>`);
      if (warnCount) segs.push(`<div class="pool-seg" style="width:${(warnCount/total)*100}%; background:var(--warn);"></div>`);
      if (errCount) segs.push(`<div class="pool-seg" style="width:${(errCount/total)*100}%; background:var(--err);"></div>`);
      bar.innerHTML = segs.join('');
    }

    const box = document.getElementById('accountsContainer');
    if (!total) {
      box.innerHTML = `
        <div class="card">
          <div class="empty-state">
            <div class="empty-cat-pad">__SLEEPY_CAT_SVG__</div>
            <div class="empty-title">黑猫打盹中 · 暂无 Google 账号</div>
            <div class="empty-sub">添加 Pro 或 Ultra 个人账号后即可开火做饭、自动按比例均衡调度，支持本地官登一键抓号或粘贴 Cookie。</div>
            <div class="row-flex" style="margin-top:6px;">
              <a class="btn btn-primary" href="/__zy/admin/accounts/local-login-bat" onclick="toast('已下载，双击运行登录即可')">下载本地官登器 (.bat)</a>
              <button class="btn btn-ghost" onclick="openModal('modalImportAcc')">粘贴 Cookie</button>
            </div>
          </div>
        </div>`;
      return;
    }

    box.innerHTML = '<div class="acc-grid">' + accs.map((a, idx) => {
      const t = (a.tier || 'Free');
      const tCls = t.toLowerCase().includes('ultra') ? 'b-ultra' : (t.toLowerCase() === 'pro' ? 'b-info' : 'b-dim');
      const stDot = a.session_expired ? '<span class="dot-st dot-err">Cookie 失效</span>' :
                    (!a.enabled ? '<span class="dot-st dot-warn">已停用</span>' : '<span class="dot-st dot-ok">在线可用</span>');
      const email = a.email || '';
      const title = (a.name && a.name !== 'Google') ? a.name : (email || a.id);
      return `
        <div class="acc-card">
          <div class="acc-top">
            <div class="acc-id-row">
              <span class="acc-idx tnum">${idx + 1}</span>
              <span class="acc-title">${escAttr(title)}</span>
              <span class="badge ${tCls}">${escAttr(t)}</span>
            </div>
            <button type="button" role="switch" class="g-switch" aria-checked="${a.enabled ? 'true' : 'false'}"
              title="${a.enabled ? '点击停用账号' : '点击启用账号'}"
              onclick="accAction('${escAttr(a.id)}','toggle')"></button>
          </div>
          <div class="row-flex" style="justify-content:space-between;">
            ${stDot}
            <span class="muted mono" style="font-size:0.74rem;">${escAttr(a.id)}</span>
          </div>
          <div class="email-pill">
            <svg viewBox="0 0 24 24"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg>
            <span class="em-txt mono">${escAttr(email || '邮箱待探测')}</span>
            ${email ? `<button class="icon-btn" type="button" title="复制邮箱" data-em="${escAttr(email)}" onclick="navigator.clipboard.writeText(this.dataset.em);toast('已复制邮箱')">
              <svg viewBox="0 0 24 24"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
            </button>` : ''}
          </div>
          <div class="row-flex" style="justify-content:space-between;">
            <div class="usage-strip tnum">
              <span class="muted">本周期调用</span>
              <b>${a.today_total_requests || 0} 次 · ${fmtTok(a.today_total_tokens)} tok</b>
            </div>
          </div>
          <div class="row-flex" style="justify-content:flex-end;">
            <button class="btn btn-tonal btn-sm" onclick="accAction('${escAttr(a.id)}','detect_tier')">测档位</button>
            <button class="btn btn-ghost btn-sm" onclick="accAction('${escAttr(a.id)}','clear_cooldown')">清冷却</button>
            <button class="btn btn-red btn-sm" onclick="if(confirm('确认删除该账号？'))accAction('${escAttr(a.id)}','delete')">删除</button>
          </div>
        </div>`;
    }).join('') + '</div>';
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
    toast(`导入成功，共探测入库 ${r.imported_count || 0} 个 Google 账号`);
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
    toast('操作已生效');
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
        <td><b>${escAttr(u.global_name || u.username)}</b><div class="muted mono" style="font-size:0.76rem;">${escAttr(u.discord_id)}</div></td>
        <td><span class="badge b-primary">${escAttr(u.tier_id)}</span></td>
        <td class="mono">${escAttr(uText)}</td>
        <td>${escAttr(u.custom_rpm_limit ?? '默认')}</td>
        <td>${u.is_banned ? '<span class="badge b-err">已封禁</span>' : '<span class="badge b-ok">正常</span>'}</td>
        <td class="row-flex">
          <button class="btn btn-tonal btn-sm" data-did="${escAttr(u.discord_id)}" data-uname="${escAttr(u.global_name || u.username)}" onclick="openEditUser(this.dataset.did, this.dataset.uname)">调额度</button>
          <button class="btn ${u.is_banned ? 'btn-green' : 'btn-red'} btn-sm" onclick="toggleBan('${escAttr(u.discord_id)}', ${!u.is_banned})">${u.is_banned ? '解封' : '封禁'}</button>
        </td>
      </tr>`;
    }).join('');
    document.getElementById('dcUsersTable').innerHTML =
      '<thead><tr><th>Discord 用户</th><th>档位</th><th>今日已用</th><th>RPM</th><th>状态</th><th>操作</th></tr></thead><tbody>' +
      (uRows || '<tr><td colspan="6" class="muted">暂无 Discord 领取记录</td></tr>') + '</tbody>';

    const kRows = (d.keys || []).map(k => {
      const stCls = k.status_label === 'active' ? 'b-ok' : (k.status_label === 'disabled' ? 'b-warn' : 'b-err');
      return `<tr>
        <td><b>${escAttr(k.name)}</b><div class="muted mono" style="font-size:0.76rem;">${escAttr(k.owner_type)} · ${escAttr(k.key_preview)}</div></td>
        <td>
          <div class="row-flex">
            <button type="button" role="switch" class="g-switch" aria-checked="${k.enabled ? 'true' : 'false'}"
              onclick="toggleKeyField(${k.id}, 'enabled', ${!k.enabled})" title="启停该 Key"></button>
            <span class="badge ${stCls}">${escAttr(k.status_label)}</span>
          </div>
        </td>
        <td>${k.total_used} / ${k.total_limit < 0 ? '∞' : k.total_limit}</td>
        <td>
          <button class="btn ${k.save_payload ? 'btn-ghost' : 'btn-tonal'} btn-sm" onclick="toggleKeyField(${k.id}, 'save_payload', ${!k.save_payload})">
            ${k.save_payload ? '存正文' : '隐私隔离'}
          </button>
        </td>
        <td class="row-flex">
          <button class="btn btn-tonal btn-sm" data-kv="${escAttr(k.key_value)}" onclick="navigator.clipboard.writeText(this.dataset.kv);toast('已复制 Key')">复制</button>
          <button class="btn btn-red btn-sm" onclick="deleteKey(${k.id})">删除</button>
        </td>
      </tr>`;
    }).join('');
    document.getElementById('allKeysTable').innerHTML =
      '<thead><tr><th>Key 备注</th><th>启用状态</th><th>累计用量</th><th>隐私策略</th><th>操作</th></tr></thead><tbody>' +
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

/* ==================== 3. MODELS, BUCKETS & INDEPENDENT UPSTREAMS ==================== */
async function loadModelsTab() {
  try {
    const [d, upRes] = await Promise.all([
      api('/__zy/admin/tier-reference'),
      api('/__zy/admin/upstreams').catch(() => ({ upstreams: [] })),
    ]);
    window._BUCKETS = d.buckets || [];
    document.getElementById('bucketsGrid').innerHTML = window._BUCKETS.map((b, idx) => `
      <div class="kpi">
        <div class="lbl">${escAttr(b.display_name)} <span class="tip" tabindex="0" data-tip="匹配关键词：${escAttr((b.match_patterns || []).join(', '))}">?</span></div>
        <div class="val" style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
          <span>${b.default_daily_limit < 0 ? '不限' : b.default_daily_limit + ' 次/天'}</span>
          <button class="btn btn-tonal btn-sm" onclick="editBucket(window._BUCKETS[${idx}])">改额度</button>
        </div>
      </div>
    `).join('');

    const cntBadge = document.getElementById('liveModelCountBadge');
    if (d.live_model_count > 0) {
      cntBadge.textContent = `AI Studio 实时同步 (${d.live_model_count} 个在线模型)`;
      cntBadge.className = 'badge b-primary';
    } else {
      cntBadge.textContent = '配置基准表';
      cntBadge.className = 'badge b-dim';
    }
    const rows = (d.reference_rows || []).map(r => {
      const liveTag = r.live_discovered === true ? '<span class="badge b-ok" style="margin-left:6px;">在线</span>' :
                      (r.live_discovered === false ? '<span class="badge b-dim" style="margin-left:6px;">未发现</span>' : '');
      return `<tr>
        <td><b>${escAttr(r.family)}</b>${liveTag}<div class="muted mono" style="font-size:0.74rem;">${escAttr(r.model_id || '')}</div></td>
        <td><span class="badge ${r.min_tier.includes('Ultra') ? 'b-ultra' : (r.min_tier.includes('Pro') ? 'b-info' : 'b-ok')}">${escAttr(r.min_tier)}</span></td>
        <td class="muted">${escAttr(r.free)}</td>
        <td class="muted">${escAttr(r.plus)}</td>
        <td>${escAttr(r.pro)}</td>
        <td><b>${escAttr(r.ultra)}</b></td>
      </tr>`;
    }).join('');
    document.getElementById('tierRefTable').innerHTML =
      '<thead><tr><th>模型家族</th><th>最低订阅</th><th>Free</th><th>Plus</th><th>Pro</th><th>Ultra / 20X</th></tr></thead><tbody>' + rows + '</tbody>';

    renderUpstreamsList(upRes.upstreams || []);
  } catch (e) { toast(e.message); }
}
function renderUpstreamsList(list) {
  window._UPSTREAMS = list;
  const box = document.getElementById('upstreamsBox');
  if (!list.length) {
    box.innerHTML = '<div class="muted">当前使用 Google 个人账号池供电；获得赠金或外部 OpenAI 兼容 API Key 时，点击右上角「新增独立上游」即可直接接入分流。</div>';
    return;
  }
  box.innerHTML = list.map((u, idx) => {
    const mCount = Array.isArray(u.models) ? u.models.length : (u.model_count || 0);
    return `<div class="up-row">
      <div style="min-width:200px; flex:1;">
        <div class="row-flex" style="gap:6px;">
          <b>${escAttr(u.name || u.id)}</b>
          <span class="badge b-primary mono">${escAttr(u.prefix || '')}*</span>
          <span class="badge b-dim tnum">${mCount} 模型 · 并发 ${u.max_concurrency || 1}</span>
        </div>
        <div class="muted mono" style="font-size:0.77rem; margin-top:3px;">${escAttr(u.base_url || '')}</div>
      </div>
      <div class="row-flex">
        <button type="button" role="switch" class="g-switch" aria-checked="${u.enabled ? 'true' : 'false'}"
          title="启停该独立上游" onclick="toggleUpstream('${escAttr(u.id)}', ${!u.enabled})"></button>
        <button class="btn btn-tonal btn-sm" onclick="refreshUpstream('${escAttr(u.id)}')">刷新模型</button>
        <button class="btn btn-ghost btn-sm" onclick="openUpstreamModal(window._UPSTREAMS[${idx}])">编辑</button>
        <button class="btn btn-red btn-sm" onclick="deleteUpstream('${escAttr(u.id)}')">删除</button>
      </div>
    </div>`;
  }).join('');
}
function openUpstreamModal(u = null) {
  document.getElementById('upId').value = u ? (u.id || '') : '';
  document.getElementById('upModalTitle').textContent = u ? '编辑独立上游' : '新增外部 API / 赠金独立上游';
  document.getElementById('upName').value = u ? (u.name || '') : '';
  document.getElementById('upPrefix').value = u ? (u.prefix || '') : 'bonus-';
  document.getElementById('upBaseUrl').value = u ? (u.base_url || '') : '';
  document.getElementById('upApiKey').value = '';
  document.getElementById('upApiKey').placeholder = u ? '留空保持原 API Key 不变' : 'sk-... 或 AIza...';
  document.getElementById('upMaxConc').value = u ? (u.max_concurrency || 4) : 4;
  openModal('modalUpstream');
}
async function saveUpstream() {
  const id = document.getElementById('upId').value.trim();
  const name = document.getElementById('upName').value.trim();
  const prefix = document.getElementById('upPrefix').value.trim();
  const base_url = document.getElementById('upBaseUrl').value.trim();
  const api_key = document.getElementById('upApiKey').value.trim();
  const max_concurrency = Math.max(1, Number(document.getElementById('upMaxConc').value || 4));
  if (!prefix || !base_url) return toast('请填写模型前缀与 Base URL');
  const payload = { name: name || prefix, prefix, base_url, max_concurrency };
  if (api_key || !id) payload.api_key = api_key;
  try {
    const url = id ? `/__zy/admin/upstreams/${encodeURIComponent(id)}` : '/__zy/admin/upstreams';
    const r = await api(url, {
      method: id ? 'PUT' : 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload),
    });
    renderUpstreamsList(r.upstreams || []);
    closeModal('modalUpstream');
    toast(id ? '已更新独立上游' : '已添加独立上游');
  } catch (e) { toast(e.message); }
}
async function toggleUpstream(id, enabled) {
  try {
    const r = await api(`/__zy/admin/upstreams/${encodeURIComponent(id)}`, {
      method: 'PUT', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ enabled })
    });
    renderUpstreamsList(r.upstreams || []);
  } catch (e) { toast(e.message); }
}
async function refreshUpstream(id) {
  toast('正在拉取该上游模型列表...');
  try {
    const r = await api(`/__zy/admin/upstreams/${encodeURIComponent(id)}/refresh`, { method: 'POST' });
    if (r.upstreams) renderUpstreamsList(r.upstreams);
    else loadModelsTab();
    toast(r.ok === false ? ('拉取失败: ' + (r.error || '')) : '已同步上游模型');
  } catch (e) { toast(e.message); }
}
async function deleteUpstream(id) {
  if (!confirm('确认删除该独立上游？')) return;
  try {
    const r = await api(`/__zy/admin/upstreams/${encodeURIComponent(id)}`, { method: 'DELETE' });
    renderUpstreamsList(r.upstreams || []);
    toast('已删除');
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
      `<span class="dot-st ${d.reachable ? 'dot-ok' : 'dot-err'}">${d.reachable ? '在线' : '未连接'}</span> · 本机出口：<code class="mono">${escAttr(d.proxy_url)}</code> · 当前节点：<b>${escAttr(d.active_node || '-')}</b>` +
      (d.auto_resolved_node ? ` (自动优选: ${escAttr(d.auto_resolved_node)})` : '');
    const rows = (d.nodes || []).map(n => `<tr>
      <td><b>${escAttr(n.name)}</b> ${n.selected ? '<span class="badge b-primary" style="margin-left:6px;">使用中</span>' : ''}</td>
      <td><span class="badge b-dim">${escAttr(n.type)}</span></td>
      <td>${n.delay_ms > 0 ? `<span class="badge ${n.delay_ms < 500 ? 'b-ok' : 'b-warn'}">${n.delay_ms} ms</span>` : (n.delay_ms < 0 ? '<span class="badge b-err">超时</span>' : '--')}</td>
      <td><button class="btn ${n.selected ? 'btn-tonal' : 'btn-ghost'} btn-sm" data-node="${escAttr(n.name)}" onclick="selectNode(this.dataset.node)">${n.selected ? '当前节点' : '切换'}</button></td>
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
  toast('正在并发测试 Google 延迟...');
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
      <div class="kpi surface"><div class="lbl">CPU 负载</div><div class="val">${v.cpu_percent}% <span class="muted">(${v.cpu_cores}核)</span></div></div>
      <div class="kpi surface"><div class="lbl">内存占用</div><div class="val">${v.mem_used_mb} / ${v.mem_total_mb} MB</div></div>
      <div class="kpi surface"><div class="lbl">磁盘占用</div><div class="val">${v.disk_used_gb} / ${v.disk_total_gb} GB</div></div>
      <div class="kpi surface"><div class="lbl">网速 (↓ / ↑)</div><div class="val">${v.net_rx_kbps} / ${v.net_tx_kbps} <span class="muted">KB/s</span></div></div>
      <div class="kpi surface"><div class="lbl">Discord 成员</div><div class="val">${s.discord_users_total || 0}</div></div>
      <div class="kpi surface"><div class="lbl">活跃 Key</div><div class="val">${s.keys_active || 0} / ${s.keys_total || 0}</div></div>
      <div class="kpi surface"><div class="lbl">今日成功 (PT ${escAttr(s.pt_date || '')})</div><div class="val" style="color:var(--primary-ink);">${s.today_success || 0}</div></div>
      <div class="kpi surface"><div class="lbl">今日异常</div><div class="val">${s.today_errors || 0}</div></div>
    `;
    const svcs = d.services || {};
    document.getElementById('svcHealth').innerHTML = Object.entries(svcs).map(([k, info]) => `
      <div class="kpi">
        <div class="lbl">${escAttr(k)}</div>
        <div style="margin-top:6px; display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
          <span class="dot-st ${info.online ? 'dot-ok' : 'dot-err'}">${info.online ? '在线' : '离线'}</span>
          <span class="muted mono" style="font-size:0.76rem;">${escAttr(info.detail || '')}</span>
        </div>
      </div>
    `).join('');

    const mat = d.matrix;
    const tbl = document.getElementById('matrixTable');
    if (!mat || !mat.accounts || !mat.accounts.length) {
      tbl.innerHTML = '<tr><td class="muted" style="padding:18px 10px;">暂无 Google 账号数据，请先在左侧「Google 账号池」添加账号。</td></tr>';
      return;
    }
    if (mat.strategy) document.getElementById('rotatorStrategySel').value = mat.strategy;
    const models = mat.models || [];
    const labels = mat.model_labels || {};
    let html = '<thead><tr><th>账号 / 邮箱</th><th>档位</th><th>状态</th>' +
      models.map(m => `<th>${escAttr(labels[m] || m)}</th>`).join('') + '</tr></thead><tbody>';
    for (const acc of mat.accounts) {
      const stBadge = acc.session_expired ? '<span class="dot-st dot-err">失效</span>' :
                      (!acc.enabled ? '<span class="dot-st dot-warn">停用</span>' : '<span class="dot-st dot-ok">正常</span>');
      const primaryAcc = (acc.email && (!acc.name || acc.name === 'Google')) ? acc.email : (acc.name || acc.email || acc.account_id);
      const subAcc = (acc.email && primaryAcc !== acc.email)
        ? acc.email
        : (acc.email ? `${acc.name || 'Google'} · ${acc.account_id}` : `未检测邮箱 · ${acc.account_id}`);
      html += `<tr><td><b>${escAttr(primaryAcc)}</b><div class="muted mono" style="font-size:0.75rem;">${escAttr(subAcc)}</div></td><td><span class="badge ${String(acc.tier).toLowerCase().includes('ultra') ? 'b-ultra' : 'b-info'}">${escAttr(acc.tier)}</span></td><td>${stBadge}</td>`;
      for (const m of models) {
        const c = (acc.models || {})[m] || {};
        if (c.supported === false) {
          html += `<td><span class="badge b-dim">仅 ${escAttr(c.required_tier || '高阶')}</span></td>`;
          continue;
        }
        const cls = !c.available ? 'b-err' : (c.remaining_pct < 25 ? 'b-warn' : 'b-ok');
        const txt = c.cooldown_remaining > 0 ? `冷却 ${c.cooldown_remaining}s` : `${c.used || 0}/${c.limit || 0}`;
        const tokLine = c.token_limit > 0 ? `<span class="tok-sub">${fmtTok(c.tokens_used)}/${fmtTok(c.token_limit)}</span>` : '';
        html += `<td><span class="badge ${cls}">${escAttr(txt)}</span>${tokLine}</td>`;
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
      <td class="muted">${escAttr(new Date(l.ts * 1000).toLocaleString())}</td>
      <td><b>${escAttr(l.key_name)}</b></td>
      <td><span class="badge b-info">${escAttr(l.protocol)}</span> <span class="mono">${escAttr(l.model)}</span> <span class="badge b-primary">${escAttr(l.bucket_id)}</span></td>
      <td><span class="badge ${l.status_code === 200 ? 'b-ok' : 'b-err'}">${l.status_code}</span></td>
      <td>${Math.round(l.duration_ms)} ms</td>
      <td>${l.total_tokens || 0}</td>
      <td class="muted">${escAttr(l.error_message || (l.has_payload ? '已留存' : '隐私隔离'))}</td>
    </tr>`).join('');
    document.getElementById('logsTable').innerHTML =
      '<thead><tr><th>时间</th><th>Key</th><th>协议 / 模型 / 桶</th><th>状态</th><th>耗时</th><th>Tokens</th><th>说明</th></tr></thead><tbody>' +
      (rows || '<tr><td colspan="7" class="muted">暂无调用记录</td></tr>') + '</tbody>';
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
    if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'v') return;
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
          badge.textContent = '已检测到登录态，正在自动抓号入库...';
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
    toast(`抓取成功，自动入库 ${r.imported_count || 1} 个账号，已释放浏览器内存`);
    await closeWebLogin(false);
    loadAccountsTab();
  } catch (e) {
    WL_AUTO_CAPTURED = false;
    toast(e.message);
  } finally {
    btn.disabled = false; btn.textContent = '我已登录，立即抓取入库';
  }
}

async function closeWebLogin(callStop = true) {
  if (WL_WS) { try { WL_WS.close(); } catch {} WL_WS = null; }
  closeModal('modalWebLogin');
  if (callStop) {
    try { await api('/__zy/admin/weblogin/stop', { method: 'POST' }); } catch {}
  }
}

initCsrf().then(loadAccountsTab);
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
