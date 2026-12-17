"""Generates a zero-dependency Windows .bat/.ps1 script for local official AI Studio login & auto-sync.

Runs the user's real local Chrome or Edge on Windows (full YubiKey / Passkey support, 0ms latency,
trusted local fingerprint & IP), captures all HttpOnly Google cookies via local CDP `Storage.getCookies`
using built-in .NET `ClientWebSocket` (no Python or browser extension required), and pushes them
straight to the Egg-Relay-ZY gateway using a 10-minute single-use Sync Token.
"""

from __future__ import annotations

import base64
import secrets
import threading
import time
from typing import Any

_TOKEN_LOCK = threading.Lock()
_SYNC_TOKENS: dict[str, dict[str, Any]] = {}


def issue_sync_token(*, ttl_seconds: int = 600, name_prefix: str = "Google") -> dict[str, Any]:
    now = time.time()
    token = f"zysync_{secrets.token_urlsafe(24)}"
    with _TOKEN_LOCK:
        # Prune expired tokens
        for k in [tk for tk, v in _SYNC_TOKENS.items() if float(v.get("exp", 0)) < now]:
            _SYNC_TOKENS.pop(k, None)
        _SYNC_TOKENS[token] = {
            "exp": now + float(ttl_seconds),
            "name_prefix": (name_prefix or "Google").strip(),
            "used": False,
        }
    return {"token": token, "expires_in": ttl_seconds}


def consume_sync_token(token: str, *, burn: bool = True) -> dict[str, Any] | None:
    now = time.time()
    with _TOKEN_LOCK:
        info = _SYNC_TOKENS.get(token)
        if not info or float(info.get("exp", 0)) < now or info.get("used"):
            return None
        if burn:
            info["used"] = True
        return dict(info)


def render_windows_ps1(*, gateway_url: str, sync_token: str, name_prefix: str = "Google") -> str:
    """Render a self-contained PowerShell 5.1+ script using built-in .NET ClientWebSocket."""
    gw = gateway_url.rstrip("/")
    safe_prefix = name_prefix.replace("'", "''")
    return rf"""# Egg-Relay-ZY 本地官方 AI Studio 登录自动抓号同步工具（零依赖 / 支持 YubiKey & Passkey）
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$GatewayUrl = '{gw}'
$SyncToken = '{sync_token}'
$NamePrefix = '{safe_prefix}'
$CdpPort = 9229
$ProfileDir = Join-Path $env:LOCALAPPDATA 'EggRelayZY\LoginBrowserProfile'

Write-Host '======================================================' -ForegroundColor Cyan
Write-Host '  Egg-Relay-ZY 本地官方 AI Studio 登录自动同步工具' -ForegroundColor Yellow
Write-Host '  * 使用你本机正版 Chrome/Edge，原生支持 YubiKey/Passkey' -ForegroundColor Green
Write-Host '  * 登完自动抓取全部 HttpOnly Cookie 推送至 VPS，零风控' -ForegroundColor Green
Write-Host '======================================================' -ForegroundColor Cyan
Write-Host ''

# 1. 自动查找本机 Chrome 或 Edge
$candidates = @(
    "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "${{env:ProgramFiles(x86)}}\Google\Chrome\Application\chrome.exe",
    "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe",
    "${{env:ProgramFiles(x86)}}\Microsoft\Edge\Application\msedge.exe",
    "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe"
)
$browser = $candidates | Where-Object {{ Test-Path $_ }} | Select-Object -First 1
if (-not $browser) {{
    Write-Host '[错误] 未在本机找到 Chrome 或 Microsoft Edge 浏览器。' -ForegroundColor Red
    Read-Host '按回车退出'
    exit 1
}}
Write-Host "[1/3] 启动本机浏览器: $browser" -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $ProfileDir | Out-Null

$browserArgs = @(
    "--remote-debugging-port=$CdpPort",
    "--remote-debugging-address=127.0.0.1",
    "--user-data-dir=`"$ProfileDir`"",
    "--no-first-run",
    "--no-default-browser-check",
    "https://aistudio.google.com/"
)
$proc = Start-Process -FilePath $browser -ArgumentList $browserArgs -PassThru

# 2. 等待本地 CDP 调试端口就绪
$wsUrl = $null
for ($i = 0; $i -lt 30; $i++) {{
    Start-Sleep -Milliseconds 400
    try {{
        $ver = Invoke-RestMethod -Uri "http://127.0.0.1:$CdpPort/json/version" -TimeoutSec 2
        if ($ver.webSocketDebuggerUrl) {{
            $wsUrl = $ver.webSocketDebuggerUrl
            break
        }}
    }} catch {{}}
}}
if (-not $wsUrl) {{
    Write-Host '[错误] 等待本地浏览器调试端口超时，请关闭已打开的专用登录窗口后重试。' -ForegroundColor Red
    Read-Host '按回车退出'
    exit 1
}}

function Get-CdpCookies([string]$debuggerWsUrl) {{
    $ws = New-Object System.Net.WebSockets.ClientWebSocket
    $ct = [System.Threading.CancellationToken]::None
    $ws.ConnectAsync([Uri]$debuggerWsUrl, $ct).GetAwaiter().GetResult() | Out-Null
    try {{
        $cmd = '{{"id":1,"method":"Storage.getCookies","params":{{}}}}'
        $sendBytes = [System.Text.Encoding]::UTF8.GetBytes($cmd)
        $seg = New-Object System.ArraySegment[byte](,$sendBytes)
        $ws.SendAsync($seg, [System.Net.WebSockets.WebSocketMessageType]::Text, $true, $ct).GetAwaiter().GetResult() | Out-Null

        $ms = New-Object System.IO.MemoryStream
        $buf = New-Object byte[] 65536
        do {{
            $rseg = New-Object System.ArraySegment[byte](,$buf)
            $res = $ws.ReceiveAsync($rseg, $ct).GetAwaiter().GetResult()
            if ($res.Count -gt 0) {{ $ms.Write($buf, 0, $res.Count) }}
        }} while (-not $res.EndOfMessage)
        $jsonText = [System.Text.Encoding]::UTF8.GetString($ms.ToArray())
        $obj = $jsonText | ConvertFrom-Json
        return $obj.result.cookies
    }} finally {{
        try {{ $ws.Dispose() }} catch {{}}
    }}
}}

Write-Host '[2/3] 请在弹出的官方窗口中正常登录 Google AI Studio（支持 YubiKey / Passkey）...' -ForegroundColor Yellow
Write-Host '      登录完成后进入 AI Studio 主界面，本窗口会自动抓取并同步！' -ForegroundColor Gray

$captured = $null
$deadline = (Get-Date).AddMinutes(10)
while ((Get-Date) -lt $deadline) {{
    Start-Sleep -Seconds 2
    try {{
        $pages = Invoke-RestMethod -Uri "http://127.0.0.1:$CdpPort/json/list" -TimeoutSec 2
        $onAiStudio = $false
        foreach ($p in $pages) {{
            if ($p.type -eq 'page' -and $p.url -like 'https://aistudio.google.com/*' -and $p.url -notlike '*accounts.google.com*') {{
                $onAiStudio = $true
                break
            }}
        }}
        if (-not $onAiStudio) {{ continue }}

        $all = Get-CdpCookies $wsUrl
        $google = @()
        $names = @{{}}
        foreach ($c in $all) {{
            $dom = ([string]$c.domain).ToLower()
            if ($dom -like '*google.com*' -or $dom -like '*googleusercontent.com*') {{
                $names[[string]$c.name] = $true
                $google += @{{
                    domain = $c.domain
                    expirationDate = $c.expires
                    hostOnly = $c.hostOnly
                    httpOnly = $c.httpOnly
                    name = $c.name
                    path = $c.path
                    sameSite = $c.sameSite
                    secure = $c.secure
                    session = (-not $c.expires)
                    value = $c.value
                }}
            }}
        }}
        $hasPsid = $names.ContainsKey('__Secure-1PSID') -or $names.ContainsKey('__Secure-3PSID') -or $names.ContainsKey('SID')
        $hasSapi = $names.ContainsKey('SAPISID') -or $names.ContainsKey('__Secure-1PAPISID') -or $names.ContainsKey('__Secure-3PAPISID')
        if ($hasPsid -and $hasSapi) {{
            $captured = $google
            break
        }}
    }} catch {{}}
}}

if (-not $captured) {{
    Write-Host '[超时] 10 分钟内未检测到完整登录态。' -ForegroundColor Red
    Read-Host '按回车退出'
    exit 1
}}

Write-Host "[3/3] 已捕获 $($captured.Count) 条完整 Google Cookie，正在加密推送至 Egg-Relay-ZY..." -ForegroundColor Cyan
$cookiesJson = ConvertTo-Json -InputObject $captured -Depth 6 -Compress
$bodyObj = @{{
    sync_token = $SyncToken
    name_prefix = $NamePrefix
    cookies = $cookiesJson
}}
$bodyBytes = [System.Text.Encoding]::UTF8.GetBytes(($bodyObj | ConvertTo-Json -Depth 4 -Compress))

try {{
    $resp = Invoke-RestMethod -Method Post -Uri "$GatewayUrl/__zy/admin/accounts/sync-by-token" -ContentType 'application/json; charset=utf-8' -Body $bodyBytes -TimeoutSec 40
    Write-Host ''
    Write-Host "🎉 同步成功！共自动识别入库 $($resp.imported_count) 个 Google 账号：" -ForegroundColor Green
    foreach ($acc in $resp.accounts) {{
        Write-Host "   - $($acc.name) | $($acc.email) | 订阅档位: $($acc.tier)" -ForegroundColor Green
    }}
    Write-Host ''
    Write-Host '现在可以关闭登录浏览器与本窗口，回到 /admin 页面刷新即可看到账号！' -ForegroundColor Yellow
}} catch {{
    Write-Host "[同步失败] $($_.Exception.Message)" -ForegroundColor Red
    if ($_.ErrorDetails -and $_.ErrorDetails.Message) {{
        Write-Host $_.ErrorDetails.Message -ForegroundColor Red
    }}
}}
Read-Host '按回车退出'
"""


def render_windows_bat(*, gateway_url: str, sync_token: str, name_prefix: str = "Google") -> str:
    """Wrap the PowerShell script into a double-clickable .bat file using UTF-16LE Base64 -EncodedCommand."""
    ps1 = render_windows_ps1(
        gateway_url=gateway_url,
        sync_token=sync_token,
        name_prefix=name_prefix,
    )
    b64 = base64.b64encode(ps1.encode("utf-16-le")).decode("ascii")
    return (
        "@echo off\r\n"
        "chcp 65001 >nul\r\n"
        "title Egg-Relay-ZY 本地官方 AI Studio 登录同步\r\n"
        f"powershell -NoProfile -ExecutionPolicy Bypass -EncodedCommand {b64}\r\n"
    )
