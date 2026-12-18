"""Shared GGGateway-inspired minimalist pale-teal (淡蓝绿) design tokens & 3-mode theme widget.

Follows Ponytail full-mode discipline:
- Zero external CSS/JS frameworks or build steps.
- Native CSS `color-scheme` + `@media (prefers-color-scheme: dark)` + `[data-theme-mode]`
  supporting strictly 3 modes: `light` (浅色), `dark` (深色), `system` (跟随系统).
- Includes GGGateway signature primitives: GatewayCard, Split OverviewMetrics, Pill Switch,
  PoolHealth bar, Centered EmptyState, 6px Tonal Badges, and DotStatusText.
"""

from __future__ import annotations

THEME_BOOT_SCRIPT = """<script>
(function(){
  try {
    var m = localStorage.getItem('egg_theme');
    document.documentElement.dataset.themeMode = (m === 'light' || m === 'dark') ? m : 'system';
  } catch (e) {
    document.documentElement.dataset.themeMode = 'system';
  }
})();
</script>"""

THEME_SHARED_CSS = """
  :root,
  html[data-theme-mode="light"] {
    color-scheme: light;
    --bg: #f2f7f6;
    --side: #f8fcfb;
    --surface: #ffffff;
    --surface-low: #f3f8f7;
    --surface-high: #e6f1ef;
    --border: rgba(16, 36, 35, 0.08);
    --border-strong: rgba(16, 36, 35, 0.15);
    --text: #112022;
    --muted: #5d7073;
    --primary: #149688;
    --primary-hover: #0f7f73;
    --primary-ink: #0d7a6e;
    --primary-soft: rgba(20, 150, 136, 0.11);
    --primary-border: rgba(20, 150, 136, 0.28);
    --on-primary: #ffffff;
    --track: rgba(17, 32, 34, 0.07);
    --ok: #178a57;
    --ok-soft: rgba(23, 138, 87, 0.11);
    --warn: #c87108;
    --warn-soft: rgba(200, 113, 8, 0.12);
    --err: #d63638;
    --err-soft: rgba(214, 54, 56, 0.11);
    --info: #0e7c96;
    --info-soft: rgba(14, 124, 150, 0.11);
    --ultra: #0f766e;
    --ultra-soft: rgba(15, 118, 110, 0.13);
    --backdrop: rgba(12, 24, 25, 0.42);
    --shadow-card: 0 1px 2px rgba(16, 36, 35, 0.03), 0 6px 20px rgba(16, 36, 35, 0.025);
    --shadow-pop: 0 12px 32px rgba(16, 36, 35, 0.14);
  }

  @media (prefers-color-scheme: dark) {
    html:not([data-theme-mode="light"]) {
      color-scheme: dark;
      --bg: #0b1011;
      --side: #0f1517;
      --surface: #141c1e;
      --surface-low: #101719;
      --surface-high: #1c2629;
      --border: rgba(226, 242, 240, 0.08);
      --border-strong: rgba(226, 242, 240, 0.15);
      --text: #ecf3f3;
      --muted: #8fa2a5;
      --primary: #63d8c8;
      --primary-hover: #7be3d5;
      --primary-ink: #6ee2d2;
      --primary-soft: rgba(99, 216, 200, 0.13);
      --primary-border: rgba(99, 216, 200, 0.28);
      --on-primary: #062723;
      --track: rgba(255, 255, 255, 0.09);
      --ok: #47c27e;
      --ok-soft: rgba(71, 194, 126, 0.14);
      --warn: #f4a538;
      --warn-soft: rgba(244, 165, 56, 0.14);
      --err: #f06a72;
      --err-soft: rgba(240, 106, 114, 0.14);
      --info: #5cc8e0;
      --info-soft: rgba(92, 200, 224, 0.14);
      --ultra: #5eead4;
      --ultra-soft: rgba(94, 234, 212, 0.16);
      --backdrop: rgba(3, 8, 9, 0.68);
      --shadow-card: none;
      --shadow-pop: 0 14px 36px rgba(0, 0, 0, 0.56);
    }
  }

  html[data-theme-mode="dark"] {
    color-scheme: dark;
    --bg: #0b1011;
    --side: #0f1517;
    --surface: #141c1e;
    --surface-low: #101719;
    --surface-high: #1c2629;
    --border: rgba(226, 242, 240, 0.08);
    --border-strong: rgba(226, 242, 240, 0.15);
    --text: #ecf3f3;
    --muted: #8fa2a5;
    --primary: #63d8c8;
    --primary-hover: #7be3d5;
    --primary-ink: #6ee2d2;
    --primary-soft: rgba(99, 216, 200, 0.13);
    --primary-border: rgba(99, 216, 200, 0.28);
    --on-primary: #062723;
    --track: rgba(255, 255, 255, 0.09);
    --ok: #47c27e;
    --ok-soft: rgba(71, 194, 126, 0.14);
    --warn: #f4a538;
    --warn-soft: rgba(244, 165, 56, 0.14);
    --err: #f06a72;
    --err-soft: rgba(240, 106, 114, 0.14);
    --info: #5cc8e0;
    --info-soft: rgba(92, 200, 224, 0.14);
    --ultra: #5eead4;
    --ultra-soft: rgba(94, 234, 212, 0.16);
    --backdrop: rgba(3, 8, 9, 0.68);
    --shadow-card: none;
    --shadow-pop: 0 14px 36px rgba(0, 0, 0, 0.56);
  }

  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Inter", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    background: var(--bg);
    color: var(--text);
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
  }
  .tnum { font-variant-numeric: tabular-nums; }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
  .muted { color: var(--muted); font-size: 0.84rem; }
  .hidden { display: none !important; }

  ::-webkit-scrollbar { width: 6px; height: 6px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: var(--border-strong); border-radius: 999px; }

  /* 3-mode Theme Switcher (浅色 / 深色 / 跟随系统) */
  .theme-seg {
    display: inline-flex; align-items: center; padding: 3px; gap: 2px;
    border-radius: 10px; background: var(--surface-high); border: 1px solid var(--border);
  }
  .theme-seg button {
    appearance: none; border: 1px solid transparent; background: transparent; color: var(--muted);
    font-size: 12px; font-weight: 500; line-height: 1; padding: 5px 9px; border-radius: 7px;
    cursor: pointer; display: inline-flex; align-items: center; gap: 4px; white-space: nowrap;
    transition: background .14s ease, color .14s ease, border-color .14s ease;
  }
  .theme-seg button:hover { color: var(--text); }
  .theme-seg button[aria-pressed="true"] {
    background: var(--surface); color: var(--primary-ink);
    border-color: var(--border); font-weight: 600;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
  }
  .theme-seg svg { width: 13px; height: 13px; stroke: currentColor; fill: none; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; flex-shrink: 0; }

  /* GGGateway Brand Monogram */
  .brand-mark {
    width: 34px; height: 34px; border-radius: 11px;
    background: var(--primary-soft); border: 1px solid var(--primary-border); color: var(--primary-ink);
    display: inline-flex; align-items: center; justify-content: center;
    font-weight: 700; font-size: 15px; flex-shrink: 0;
  }

  /* GGGateway SectionTitle, GatewayCard & Divider */
  .sec-head {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    margin: 20px 0 8px; padding: 0 3px;
  }
  .sec-title {
    font-size: 0.82rem; font-weight: 600; color: var(--muted);
    letter-spacing: 0.02em; display: inline-flex; align-items: center; gap: 6px;
  }
  .sec-link {
    appearance: none; border: 0; background: transparent; padding: 2px 4px;
    font-size: 0.8rem; font-weight: 600; color: var(--primary-ink);
    cursor: pointer; display: inline-flex; align-items: center; gap: 2px; text-decoration: none;
  }
  .sec-link:hover { opacity: 0.82; }
  .card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 16px;
    padding: 16px 18px; margin-bottom: 14px; box-shadow: var(--shadow-card);
  }
  .g-div { height: 1px; background: var(--border); margin: 12px 0; border: 0; }

  /* GGGateway Split OverviewMetrics Row (Dashboard.kt) */
  .metric-split {
    display: flex; align-items: center; gap: 12px; flex-wrap: wrap;
  }
  .metric-col {
    flex: 1; min-width: 110px; padding: 2px 4px;
  }
  .metric-col.clickable {
    cursor: pointer; border-radius: 9px; transition: background .14s ease;
  }
  .metric-col.clickable:hover { background: var(--surface-low); }
  .metric-lbl { font-size: 0.76rem; color: var(--muted); font-weight: 500; margin-bottom: 3px; }
  .metric-val { font-size: 1.15rem; font-weight: 700; font-variant-numeric: tabular-nums; line-height: 1.2; }
  .v-div { width: 1px; height: 34px; background: var(--border); flex-shrink: 0; }

  /* GGGateway Multi-Segment PoolHealth Bar (Accounts.kt) */
  .pool-bar {
    height: 6px; width: 100%; border-radius: 999px; background: var(--track);
    overflow: hidden; display: flex; gap: 2px;
  }
  .pool-seg { height: 100%; border-radius: 999px; transition: width .25s ease; }

  /* GGGateway Centered EmptyState (Accounts.kt) */
  .empty-state {
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; padding: 26px 16px; gap: 8px;
  }
  .empty-icon {
    width: 48px; height: 48px; border-radius: 14px;
    background: var(--primary-soft); color: var(--primary-ink);
    display: inline-flex; align-items: center; justify-content: center; margin-bottom: 2px;
  }
  .empty-icon svg { width: 22px; height: 22px; stroke: currentColor; fill: none; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
  .empty-title { font-size: 0.98rem; font-weight: 600; color: var(--text); }
  .empty-sub { font-size: 0.83rem; color: var(--muted); max-width: 380px; line-height: 1.55; }

  /* GGGateway Material3 Pill Switch */
  .g-switch {
    appearance: none; width: 38px; height: 22px; border-radius: 999px;
    background: var(--surface-high); border: 1px solid var(--border-strong);
    position: relative; cursor: pointer; flex-shrink: 0; padding: 0;
    transition: background .16s ease, border-color .16s ease;
  }
  .g-switch::after {
    content: ""; position: absolute; top: 2px; left: 2px;
    width: 16px; height: 16px; border-radius: 50%;
    background: var(--muted); transition: transform .16s ease, background .16s ease;
  }
  .g-switch[aria-checked="true"] {
    background: var(--primary); border-color: var(--primary);
  }
  .g-switch[aria-checked="true"]::after {
    transform: translateX(16px); background: var(--on-primary);
  }

  /* GGGateway 6px Tonal Badges & DotStatusText */
  .badge {
    display: inline-flex; align-items: center; gap: 4px;
    padding: 2.5px 7px; border-radius: 6px;
    font-size: 0.74rem; font-weight: 600; line-height: 1.35;
    white-space: nowrap; font-variant-numeric: tabular-nums;
  }
  .b-ok { background: var(--ok-soft); color: var(--ok); }
  .b-warn { background: var(--warn-soft); color: var(--warn); }
  .b-err { background: var(--err-soft); color: var(--err); }
  .b-info { background: var(--info-soft); color: var(--info); }
  .b-ultra { background: var(--ultra-soft); color: var(--ultra); }
  .b-primary { background: var(--primary-soft); color: var(--primary-ink); }
  .b-dim { background: var(--surface-high); color: var(--muted); }

  .dot-st {
    display: inline-flex; align-items: center; gap: 6px;
    font-size: 0.78rem; font-weight: 500;
  }
  .dot-st::before {
    content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; flex-shrink: 0;
  }
  .dot-ok { color: var(--ok); }
  .dot-warn { color: var(--warn); }
  .dot-err { color: var(--err); }

  /* Buttons (GGGateway Material3 Filled / FilledTonal / Outlined) */
  .btn {
    appearance: none; border: 1px solid transparent; border-radius: 10px;
    padding: 8px 14px; font-size: 0.85rem; font-weight: 600; line-height: 1.25;
    cursor: pointer; display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    text-decoration: none; background: var(--primary); color: var(--on-primary);
    transition: background .14s ease, border-color .14s ease, color .14s ease, opacity .14s ease;
    white-space: nowrap;
  }
  .btn:hover { background: var(--primary-hover); }
  .btn:disabled { opacity: 0.5; cursor: not-allowed; }
  .btn svg { width: 15px; height: 15px; stroke: currentColor; fill: none; stroke-width: 1.85; stroke-linecap: round; stroke-linejoin: round; flex-shrink: 0; }
  .btn-primary, .btn-amber { background: var(--primary); color: var(--on-primary); }
  .btn-primary:hover, .btn-amber:hover { background: var(--primary-hover); }
  .btn-tonal { background: var(--primary-soft); color: var(--primary-ink); border-color: var(--primary-border); }
  .btn-tonal:hover { background: var(--primary-border); }
  .btn-ghost { background: var(--surface-low); color: var(--text); border-color: var(--border-strong); }
  .btn-ghost:hover { background: var(--surface-high); }
  .btn-red, .btn-danger { background: var(--err-soft); color: var(--err); border-color: transparent; }
  .btn-red:hover, .btn-danger:hover { border-color: var(--err); }
  .btn-green { background: var(--ok-soft); color: var(--ok); border-color: transparent; }
  .btn-green:hover { border-color: var(--ok); }
  .btn-sm { padding: 5px 10px; font-size: 0.78rem; border-radius: 8px; }

  /* Clean Inputs */
  input, select, textarea {
    background: var(--surface-low); border: 1px solid var(--border-strong); color: var(--text);
    border-radius: 10px; padding: 8px 11px; font-size: 0.86rem; width: 100%; outline: none;
    transition: border-color .15s ease, box-shadow .15s ease, background .15s ease;
  }
  input:focus, select:focus, textarea:focus {
    border-color: var(--primary); background: var(--surface); box-shadow: 0 0 0 3px var(--primary-soft);
  }

  /* Viewport-clamped ? Tooltip Portal */
  .tip {
    position: relative; display: inline-flex; align-items: center; justify-content: center;
    width: 16px; height: 16px; border-radius: 50%; font-size: 10.5px; font-weight: 700;
    color: var(--muted); border: 1px solid var(--border-strong); background: var(--surface-low);
    cursor: help; flex-shrink: 0; user-select: none; transition: color .14s, border-color .14s, background .14s;
  }
  .tip:hover, .tip:focus { color: var(--primary-ink); border-color: var(--primary); background: var(--primary-soft); outline: none; }
  #zyTipBox {
    position: fixed; left: -9999px; top: -9999px; width: max-content; max-width: 310px;
    padding: 9px 12px; border-radius: 10px; font-size: 12.5px; font-weight: 400; line-height: 1.55;
    color: var(--text); background: var(--surface); border: 1px solid var(--primary-border);
    box-shadow: var(--shadow-pop); pointer-events: none;
    opacity: 0; visibility: hidden; transition: opacity .12s ease; z-index: 9999; white-space: normal;
  }
  #zyTipBox.show { opacity: 1; visibility: visible; }

  /* Toast */
  .toast {
    position: fixed; right: 20px; bottom: 20px;
    background: var(--surface); color: var(--text); border: 1px solid var(--primary-border);
    padding: 10px 16px; border-radius: 11px; font-size: 0.86rem; font-weight: 500;
    box-shadow: var(--shadow-pop); opacity: 0; transform: translateY(4px); pointer-events: none;
    transition: opacity .18s ease, transform .18s ease; z-index: 500;
  }
  .toast.show { opacity: 1; transform: translateY(0); }
"""

THEME_SWITCHER_HTML = """<div class="theme-seg" role="group" aria-label="主题选择">
  <button type="button" data-theme-set="light" title="浅色模式">
    <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>
    <span>浅色</span>
  </button>
  <button type="button" data-theme-set="dark" title="深色模式">
    <svg viewBox="0 0 24 24"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
    <span>深色</span>
  </button>
  <button type="button" data-theme-set="system" title="跟随系统">
    <svg viewBox="0 0 24 24"><rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/></svg>
    <span>跟随系统</span>
  </button>
</div>"""

THEME_WIDGET_JS = """
(function initEggThemeAndTips() {
  function syncThemeButtons(mode) {
    document.querySelectorAll('[data-theme-set]').forEach(function(btn) {
      btn.setAttribute('aria-pressed', btn.getAttribute('data-theme-set') === mode ? 'true' : 'false');
    });
  }
  window.setEggTheme = function(mode) {
    var clean = (mode === 'light' || mode === 'dark') ? mode : 'system';
    document.documentElement.dataset.themeMode = clean;
    try { localStorage.setItem('egg_theme', clean); } catch (e) {}
    syncThemeButtons(clean);
  };
  syncThemeButtons(document.documentElement.dataset.themeMode || 'system');
  document.addEventListener('click', function(e) {
    var btn = e.target && e.target.closest ? e.target.closest('[data-theme-set]') : null;
    if (btn) window.setEggTheme(btn.getAttribute('data-theme-set'));
  });

  var box = document.getElementById('zyTipBox');
  if (!box) return;
  var activeTip = null;
  function showTip(el) {
    var text = el.getAttribute('data-tip');
    if (!text) return;
    activeTip = el;
    box.textContent = text;
    box.style.left = '0px';
    box.style.top = '0px';
    box.classList.add('show');
    var r = el.getBoundingClientRect();
    var bw = box.offsetWidth, bh = box.offsetHeight, pad = 10;
    var top = (r.top < bh + 20) ? (r.bottom + 8) : (r.top - bh - 8);
    if (top + bh > window.innerHeight - pad) top = Math.max(pad, r.top - bh - 8);
    if (top < pad) top = pad;
    var left = r.left + (r.width / 2) - (bw / 2);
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
  document.addEventListener('mouseover', function(e) {
    var t = e.target && e.target.closest ? e.target.closest('.tip[data-tip]') : null;
    if (t) showTip(t);
  });
  document.addEventListener('mouseout', function(e) {
    if (activeTip && (!e.relatedTarget || !activeTip.contains(e.relatedTarget))) hideTip();
  });
  document.addEventListener('focusin', function(e) {
    var t = e.target && e.target.closest ? e.target.closest('.tip[data-tip]') : null;
    if (t) showTip(t);
  });
  document.addEventListener('focusout', function() { if (activeTip) hideTip(); });
  window.addEventListener('scroll', hideTip, true);
})();
"""

LOGIN_ZY_HTML = (
    r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>登录控制台 · 雲妈小锅饭</title>
__THEME_BOOT_SCRIPT__
<style>
__THEME_SHARED_CSS__
  body {
    min-height: 100vh; display: flex; flex-direction: column;
    align-items: center; justify-content: center; padding: 20px;
  }
  .login-card {
    width: 100%; max-width: 396px; padding: 34px 30px 26px;
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 18px; box-shadow: var(--shadow-card);
  }
  .login-top {
    display: flex; flex-direction: column; align-items: center; gap: 10px; margin-bottom: 24px;
  }
  .login-top .brand-mark { width: 42px; height: 42px; border-radius: 13px; font-size: 17px; }
  h1 { font-size: 1.3rem; font-weight: 700; margin: 0; letter-spacing: -0.01em; }
  .sub { font-size: 0.84rem; color: var(--muted); text-align: center; margin: 0; }
  .field { position: relative; margin-bottom: 14px; }
  .field input { height: 44px; padding: 0 44px 0 14px; font-size: 0.92rem; border-radius: 11px; }
  .toggle {
    position: absolute; right: 10px; top: 50%; transform: translateY(-50%);
    border: none; background: transparent; cursor: pointer; color: var(--muted);
    padding: 5px; display: inline-flex; align-items: center; justify-content: center; border-radius: 6px;
  }
  .toggle:hover { color: var(--text); background: var(--surface-high); }
  .toggle svg { width: 16px; height: 16px; stroke: currentColor; fill: none; stroke-width: 1.8; }
  button.submit { width: 100%; height: 44px; font-size: 0.92rem; border-radius: 11px; }
  .msg { margin-top: 12px; font-size: 0.82rem; text-align: center; min-height: 18px; }
  .msg.err { color: var(--err); }
  .msg.ok { color: var(--ok); }
  .login-foot {
    margin-top: 18px; padding-top: 14px; border-top: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
  }
</style>
</head>
<body>
<div class="login-card">
  <div class="login-top">
    <div class="brand-mark">雲</div>
    <h1>雲妈小锅饭</h1>
    <p class="sub">输入管理员密码进入管理控制台</p>
  </div>
  <form id="f">
    <div class="field">
      <input id="pw" type="password" placeholder="管理员密码" autocomplete="current-password" autofocus />
      <button class="toggle" type="button" id="tg" title="显示或隐藏密码" aria-label="显示或隐藏密码">
        <svg viewBox="0 0 24 24"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
      </button>
    </div>
    <button class="btn btn-primary submit" type="submit" id="sb">进入控制台</button>
    <div class="msg" id="msg"></div>
  </form>
  <div class="login-foot">
    <a href="/portal" class="muted" style="text-decoration:none;font-size:0.78rem;">← 返回小锅饭门户</a>
    __THEME_SWITCHER_HTML__
  </div>
</div>
<script>
__THEME_WIDGET_JS__
var f=document.getElementById('f'),pw=document.getElementById('pw'),
    sb=document.getElementById('sb'),msg=document.getElementById('msg'),
    tg=document.getElementById('tg');
tg.onclick=function(){pw.type=pw.type==='password'?'text':'password';};
f.onsubmit=async function(e){
  e.preventDefault();
  msg.textContent='';msg.className='msg';
  if(!pw.value){msg.textContent='请输入密码';msg.className='msg err';return;}
  sb.disabled=true;sb.textContent='验证中...';
  try{
    var pm=location.pathname.match(/^\/portal-([A-Za-z0-9_-]+)/);
    var r=await fetch('/__gateway/login',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({password:pw.value,portal:pm?pm[1]:''})});
    var j=await r.json().catch(function(){return {};});
    if(r.ok&&j.success){
      msg.textContent='验证通过，正在跳转...';msg.className='msg ok';
      location.replace('/admin');
    }else{
      msg.textContent=j.message||'密码错误';msg.className='msg err';
      sb.disabled=false;sb.textContent='进入控制台';
    }
  }catch(err){
    msg.textContent='网络错误，请重试';msg.className='msg err';
    sb.disabled=false;sb.textContent='进入控制台';
  }
};
</script>
</body>
</html>"""
    .replace("__THEME_BOOT_SCRIPT__", THEME_BOOT_SCRIPT)
    .replace("__THEME_SHARED_CSS__", THEME_SHARED_CSS)
    .replace("__THEME_SWITCHER_HTML__", THEME_SWITCHER_HTML)
    .replace("__THEME_WIDGET_JS__", THEME_WIDGET_JS)
)
