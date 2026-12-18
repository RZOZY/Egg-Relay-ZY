"""Shared GGGateway-inspired minimalist pale-teal (淡蓝绿) design tokens, 雲妈 Black Cat vector artwork, & 3-mode theme widget.

Follows Ponytail full-mode discipline:
- Zero external CSS/JS frameworks, external images, or build steps.
- Hand-crafted scalable inline SVG Black Cat identity distilled from user's reference art:
  1) `BRAND_CAT_HTML` & `FAVICON_LINK_HTML`: Wide-eyed velvet black cat with pale-mint round O-eyes,
     warm amber nose, delicate whiskers, and dark-mode rim outline so it pops on both light & dark surfaces.
  2) `GUARD_CAT_SVG`: Half-lidded sketchy-rim black cat guarding the `/login` entrance.
  3) `SLEEPY_CAT_SVG`: Napping loaf black cat with curved closed eyes & tiny butterfly for warm empty states.
- Native CSS `color-scheme` + `@media (prefers-color-scheme: dark)` + `[data-theme-mode]`
  supporting strictly 3 modes: `light` (浅色), `dark` (深色), `system` (跟随系统).
"""

from __future__ import annotations

from urllib.parse import quote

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

# Browser tab SVG Favicon: pale-teal rounded tile + wide-eyed black cat with amber nose
_FAVICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" rx="16" fill="#bfece4"/>'
    '<path d="M13 54 C13 36 16 27 17 12 L27 23 C30 22 34 22 37 23 L47 12 C48 27 51 36 51 54 Z" '
    'fill="#121719" stroke="#ffffff" stroke-width="2" stroke-linejoin="round"/>'
    '<circle cx="24.5" cy="36" r="6.3" fill="#f3fdfa"/>'
    '<circle cx="39.5" cy="36" r="6.3" fill="#f3fdfa"/>'
    '<circle cx="25.2" cy="36.2" r="3.6" fill="#101618"/>'
    '<circle cx="38.8" cy="36.2" r="3.6" fill="#101618"/>'
    '<polygon points="30.2,41.5 33.8,41.5 32,44.2" fill="#f4a938"/>'
    '</svg>'
)
FAVICON_LINK_HTML = f'<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,{quote(_FAVICON_SVG)}" />'

# Primary Brand Mascot Mark (Images 2 & 3: chunky black cat, huge pale-mint O-eyes, warm amber nose, ω mouth & whiskers)
BRAND_CAT_HTML = """<span class="brand-cat" aria-hidden="true">
  <svg viewBox="0 0 64 64" class="cat-mark-svg">
    <path class="cat-ear-fill" d="M14 55 C13.5 38 15.5 27 16.5 11.5 L26.8 22.5 C30.2 21.6 33.8 21.6 37.2 22.5 L47.5 11.5 C48.5 27 50.5 38 50 55 Z"/>
    <path class="cat-inner-ear" d="M18.8 16.5 L24.5 22.6 L18.3 25 Z M45.2 16.5 L39.5 22.6 L45.7 25 Z"/>
    <g class="cat-eyes">
      <circle cx="24.2" cy="35.5" r="6.4" fill="#f2fbf9"/>
      <circle cx="39.8" cy="35.5" r="6.4" fill="#f2fbf9"/>
      <circle cx="25" cy="35.7" r="3.7" fill="#0f1517"/>
      <circle cx="39" cy="35.7" r="3.7" fill="#0f1517"/>
      <circle cx="26.4" cy="34.1" r="1.15" fill="#ffffff"/>
      <circle cx="40.4" cy="34.1" r="1.15" fill="#ffffff"/>
    </g>
    <polygon points="30.3,40.8 33.7,40.8 32,43.5" fill="#f4a938"/>
    <path d="M29.3 45.2 Q30.7 46.8 32 45.3 Q33.3 46.8 34.7 45.2" fill="none" stroke="#e2f4f0" stroke-width="1.35" stroke-linecap="round"/>
    <path class="cat-whiskers" d="M7 36.5 L15.5 38 M6.5 41 L15.5 40.8 M57 36.5 L48.5 38 M57.5 41 L48.5 40.8"/>
  </svg>
</span>"""

# Guard Black Cat for /login (Image 1: pointy ears, crisp white sketchy rim, cool half-lidded unimpressed eyes)
GUARD_CAT_SVG = """<svg viewBox="0 0 88 80" class="guard-cat-svg" aria-hidden="true">
  <path class="cat-ear-fill" d="M18 74 C17 50 19 34 21 9 L35 26 C41 24.8 47 24.8 53 26 L67 9 C69 34 71 50 70 74 Z"/>
  <g class="cat-eyes">
    <path d="M25 41 H40.5 C40.5 47.5 37.5 51 32.8 51 C28 51 25 47.5 25 41 Z" fill="#f4fbfa"/>
    <path d="M47.5 41 H63 C63 47.5 60 51 55.2 51 C50.5 51 47.5 47.5 47.5 41 Z" fill="#f4fbfa"/>
    <rect x="32.2" y="41" width="3.3" height="6.4" rx="1.6" fill="#0f1517"/>
    <rect x="53.5" y="41" width="3.3" height="6.4" rx="1.6" fill="#0f1517"/>
  </g>
  <ellipse cx="44" cy="53.2" rx="2.1" ry="1.15" fill="#f4fbfa"/>
  <path class="cat-whiskers" d="M8 47 L19 49 M7 53 L19 52.5 M80 47 L69 49 M81 53 L69 52.5"/>
</svg>"""

# Sleepy Loaf Black Cat + Butterfly for Empty States (Image 4: napping loaf cat, closed curved eyes, white whiskers & butterfly)
SLEEPY_CAT_SVG = """<svg viewBox="0 0 132 76" class="sleepy-cat-svg" aria-hidden="true">
  <!-- Tiny pale-amber/mint butterfly resting near the back -->
  <g transform="translate(92, 16) rotate(14)">
    <path d="M0 8 C-7 0 -9 11 -1 11 Z" fill="#fde68a" stroke="var(--text)" stroke-width="1.5" stroke-linejoin="round"/>
    <path d="M1 8 C8 0 10 11 2 11 Z" fill="#a7f3d0" stroke="var(--text)" stroke-width="1.5" stroke-linejoin="round"/>
    <path d="M0.5 5 L0.5 13" stroke="var(--text)" stroke-width="1.5" stroke-linecap="round"/>
  </g>
  <!-- Napping cat loaf silhouette -->
  <path class="cat-ear-fill" d="M22 58 C16 57 14 51 17 45 C19 41 21 38 22 30 C23 21 27 17 30 22 L35 28 C39 27 42 27 45 28 L51 22 C54 18 58 22 58 31 L58 35 C72 30 95 32 109 43 C117 49 118 56 109 58 C88 61 42 61 22 58 Z"/>
  <!-- Closed peaceful eyes -->
  <path d="M26 44 Q30.5 47.5 35 44 M41 44.5 Q45.5 48 50 44.5" fill="none" stroke="#f4fbfa" stroke-width="1.8" stroke-linecap="round"/>
  <circle cx="38" cy="46.2" r="0.9" fill="#f4a938"/>
  <!-- Drooping white whiskers -->
  <path d="M9 43 Q16 42 21 45 M10 49 Q16 47 21 48.5 M53 45 Q59 42.5 65 44.5 M53 48.5 Q59 47.5 64 50" fill="none" stroke="var(--primary-ink)" stroke-width="1.4" stroke-linecap="round"/>
</svg>"""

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
    --cat-body: #141a1c;
    --cat-rim: rgba(255, 255, 255, 0.85);
    --cat-ear-in: #245c56;
    --cat-whisker: #149688;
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
      --primary-soft: rgba(99, 216, 200, 0.14);
      --primary-border: rgba(99, 216, 200, 0.30);
      --on-primary: #062723;
      --cat-body: #0c1012;
      --cat-rim: rgba(196, 245, 236, 0.78);
      --cat-ear-in: #2d6f67;
      --cat-whisker: #8ceadf;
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
    --primary-soft: rgba(99, 216, 200, 0.14);
    --primary-border: rgba(99, 216, 200, 0.30);
    --on-primary: #062723;
    --cat-body: #0c1012;
    --cat-rim: rgba(196, 245, 236, 0.78);
    --cat-ear-in: #2d6f67;
    --cat-whisker: #8ceadf;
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

  /* 雲妈 Black Cat Mascot Brand Mark */
  .brand-cat {
    width: 38px; height: 38px; border-radius: 12px;
    background: linear-gradient(145deg, var(--primary-soft), var(--surface-high));
    border: 1px solid var(--primary-border);
    display: inline-flex; align-items: center; justify-content: center;
    flex-shrink: 0; overflow: hidden; position: relative;
    transition: transform .18s cubic-bezier(.34,1.56,.64,1);
  }
  .brand-cat:hover { transform: translateY(-1px) scale(1.04); }
  .cat-mark-svg { width: 34px; height: 34px; display: block; }
  .cat-ear-fill {
    fill: var(--cat-body);
    stroke: var(--cat-rim);
    stroke-width: 1.45;
    stroke-linejoin: round;
  }
  .cat-inner-ear { fill: var(--cat-ear-in); }
  .cat-whiskers {
    fill: none; stroke: var(--cat-whisker);
    stroke-width: 1.35; stroke-linecap: round; opacity: 0.9;
  }
  .cat-eyes {
    transform-origin: 32px 35.5px;
    animation: catBlink 7.5s infinite;
  }
  @keyframes catBlink {
    0%, 94%, 98%, 100% { transform: scaleY(1); }
    96% { transform: scaleY(0.12); }
  }
  @media (prefers-reduced-motion: reduce) {
    .cat-eyes { animation: none; }
  }
  .guard-cat-svg { width: 66px; height: 60px; display: block; }
  .guard-cat-svg .cat-eyes { transform-origin: 44px 45px; }
  .sleepy-cat-svg { width: 112px; height: 64px; display: block; }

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
  .metric-split { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
  .metric-col { flex: 1; min-width: 110px; padding: 2px 4px; }
  .metric-col.clickable { cursor: pointer; border-radius: 9px; transition: background .14s ease; }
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

  /* GGGateway Centered EmptyState with Sleepy Black Cat */
  .empty-state {
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; padding: 24px 16px; gap: 8px;
  }
  .empty-cat-pad {
    padding: 8px 16px 4px; border-radius: 18px;
    background: var(--primary-soft); border: 1px solid var(--primary-border);
    display: inline-flex; align-items: center; justify-content: center; margin-bottom: 2px;
  }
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
  .g-switch[aria-checked="true"] { background: var(--primary); border-color: var(--primary); }
  .g-switch[aria-checked="true"]::after { transform: translateX(16px); background: var(--on-primary); }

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

  /* Buttons */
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
__FAVICON_LINK_HTML__
__THEME_BOOT_SCRIPT__
<style>
__THEME_SHARED_CSS__
  body {
    min-height: 100vh; display: flex; flex-direction: column;
    align-items: center; justify-content: center; padding: 20px;
  }
  .login-card {
    width: 100%; max-width: 396px; padding: 32px 30px 26px;
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 18px; box-shadow: var(--shadow-card);
  }
  .login-top {
    display: flex; flex-direction: column; align-items: center; gap: 8px; margin-bottom: 22px;
  }
  .guard-pad {
    width: 72px; height: 66px; border-radius: 18px;
    background: linear-gradient(150deg, var(--primary-soft), var(--surface-high));
    border: 1px solid var(--primary-border);
    display: inline-flex; align-items: center; justify-content: center; overflow: hidden;
  }
  h1 { font-size: 1.28rem; font-weight: 700; margin: 2px 0 0; letter-spacing: -0.01em; }
  .sub { font-size: 0.83rem; color: var(--muted); text-align: center; margin: 0; }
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
    <div class="guard-pad">__GUARD_CAT_SVG__</div>
    <h1>雲妈小锅饭</h1>
    <p class="sub">黑猫看锅中 · 输入管理员密码进入后台</p>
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
    .replace("__FAVICON_LINK_HTML__", FAVICON_LINK_HTML)
    .replace("__THEME_BOOT_SCRIPT__", THEME_BOOT_SCRIPT)
    .replace("__THEME_SHARED_CSS__", THEME_SHARED_CSS)
    .replace("__GUARD_CAT_SVG__", GUARD_CAT_SVG)
    .replace("__THEME_SWITCHER_HTML__", THEME_SWITCHER_HTML)
    .replace("__THEME_WIDGET_JS__", THEME_WIDGET_JS)
)
