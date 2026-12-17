"""Generates a zero-dependency Windows .bat/.ps1 script for local official AI Studio login & auto-sync.

Runs the user's real local Chrome or Edge on Windows (full YubiKey / Passkey support, 0ms latency,
trusted local fingerprint & IP), captures core + rotating HttpOnly Google cookies via local CDP
`Storage.getCookies` matching `extension/edge-cookie-sync/src/shared.js` filtering rules, and pushes
them straight to the Egg-Relay-ZY gateway using a 10-minute single-use Sync Token.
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
Write-Host '  * 本机正版 Chrome/Edge，原生支持 YubiKey / Passkey' -ForegroundColor Green
Write-Host '  * 自动等待登录态与旋转凭据就绪，严格按域过滤精准导入' -ForegroundColor Green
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

# 若上次专用登录端口已在运行则直接复用，否则新启动
$wsUrl = $null
try {{
    $ver = Invoke-RestMethod -Uri "http://127.0.0.1:$CdpPort/json/version" -TimeoutSec 2
    if ($ver.webSocketDebuggerUrl) {{ $wsUrl = $ver.webSocketDebuggerUrl }}
}} catch {{}}

if (-not $wsUrl) {{
    Write-Host "[1/3] 启动本机浏览器: $browser" -ForegroundColor Cyan
    New-Item -ItemType Directory -Force -Path $ProfileDir | Out-Null
    $browserArgs = @(
        "--remote-debugging-port=$CdpPort",
        "--remote-debugging-address=127.0.0.1",
        "--user-data-dir=`"$ProfileDir`"",
        "--no-first-run",
        "--no-default-browser-check",
        "https://aistudio.google.com/prompts/new_chat"
    )
    Start-Process -FilePath $browser -ArgumentList $browserArgs | Out-Null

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
}} else {{
    Write-Host "[1/3] 已复用正在运行的专用登录浏览器 (端口 $CdpPort)" -ForegroundColor Cyan
}}

if (-not $wsUrl) {{
    Write-Host '[错误] 等待本地浏览器调试端口超时，请先关闭之前打开的专用登录窗口后重试。' -ForegroundColor Red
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

$CoreNames = @('SID','HSID','SSID','APISID','SAPISID','__Secure-1PSID','__Secure-3PSID','__Secure-1PAPISID','__Secure-3PAPISID','__Secure-1PSIDTS','__Secure-3PSIDTS','SIDCC','__Secure-1PSIDCC','__Secure-3PSIDCC')
$AccountHostNames = @('LSID','__Host-1PLSID','__Host-3PLSID')

function Collect-CleanGoogleCookies([string]$debuggerWsUrl) {{
    $all = Get-CdpCookies $debuggerWsUrl
    $byName = @{{}}
    # 优先级 1：.google.com 与 aistudio.google.com 的核心/旋转 Cookie（绝不混入 OSID / __Host-GAPS / 其他子域干扰项）
    foreach ($c in $all) {{
        $dom = ([string]$c.domain).ToLower()
        $name = [string]$c.name
        $val = [string]$c.value
        if (-not $name -or -not $val) {{ continue }}
        if (($dom -eq '.google.com' -or $dom -eq 'google.com' -or $dom -eq 'aistudio.google.com' -or $dom -eq '.aistudio.google.com') -and ($CoreNames -contains $name)) {{
            $byName[$name] = @{{
                domain = $c.domain
                expirationDate = $c.expires
                hostOnly = $c.hostOnly
                httpOnly = $c.httpOnly
                name = $name
                path = $c.path
                sameSite = $c.sameSite
                secure = $c.secure
                session = (-not $c.expires)
                value = $val
            }}
        }}
    }}
    # 优先级 2：accounts.google.com 的 LSID 续期种子（不覆盖已有的 .google.com 核心 Cookie）
    foreach ($c in $all) {{
        $dom = ([string]$c.domain).ToLower()
        $name = [string]$c.name
        $val = [string]$c.value
        if (-not $name -or -not $val) {{ continue }}
        if (($dom -eq 'accounts.google.com' -or $dom -eq '.accounts.google.com') -and ($AccountHostNames -contains $name) -and (-not $byName.ContainsKey($name))) {{
            $byName[$name] = @{{
                domain = $c.domain
                expirationDate = $c.expires
                hostOnly = $c.hostOnly
                httpOnly = $c.httpOnly
                name = $name
                path = $c.path
                sameSite = $c.sameSite
                secure = $c.secure
                session = (-not $c.expires)
                value = $val
            }}
        }}
    }}
    $list = @()
    foreach ($k in $byName.Keys) {{ $list += $byName[$k] }}
    return @{{ list = $list; names = $byName }}
}}

Write-Host '[2/3] 请在弹出的官方 Chrome/Edge 中登录 Google，直到看到 AI Studio 对话主界面...' -ForegroundColor Yellow
Write-Host '      (脚本会自动跳过 /welcome 未登录页，等待完整旋转凭据就绪后再同步)' -ForegroundColor Gray

function Push-Cookies($snap) {{
    $list = $snap.list
    $names = $snap.names
    $hasPsid = $names.ContainsKey('__Secure-1PSID') -or $names.ContainsKey('SID')
    $hasSapi = $names.ContainsKey('SAPISID') -or $names.ContainsKey('__Secure-1PAPISID')
    $hasTs   = $names.ContainsKey('__Secure-1PSIDTS') -or $names.ContainsKey('__Secure-3PSIDTS') -or $names.ContainsKey('SIDCC')
    Write-Host "[3/3] 捕获核心凭据 $($list.Count) 条 (PSID:$hasPsid | SAPISID:$hasSapi | TS/SIDCC:$hasTs)，正在推送至 Altare..." -ForegroundColor Cyan

    $cookiesJson = ConvertTo-Json -InputObject $list -Depth 6 -Compress
    $bodyObj = @{{
        sync_token = $SyncToken
        name_prefix = $NamePrefix
        cookies = $cookiesJson
    }}
    $bodyBytes = [System.Text.Encoding]::UTF8.GetBytes(($bodyObj | ConvertTo-Json -Depth 4 -Compress))
    $resp = Invoke-RestMethod -Method Post -Uri "$GatewayUrl/__zy/admin/accounts/sync-by-token" -ContentType 'application/json; charset=utf-8' -Body $bodyBytes -TimeoutSec 45
    return $resp
}}

$deadline = (Get-Date).AddMinutes(10)
$autoDetected = $false
while ((Get-Date) -lt $deadline) {{
    Start-Sleep -Seconds 2
    try {{
        $pages = Invoke-RestMethod -Uri "http://127.0.0.1:$CdpPort/json/list" -TimeoutSec 2
        $onLoggedInApp = $false
        foreach ($p in $pages) {{
            if ($p.type -eq 'page' -and $p.url -like 'https://aistudio.google.com/*' -and $p.url -notlike '*/welcome*' -and $p.url -notlike '*accounts.google.com*') {{
                $onLoggedInApp = $true
                break
            }}
        }}
        if (-not $onLoggedInApp) {{ continue }}

        $snap = Collect-CleanGoogleCookies $wsUrl
        $names = $snap.names
        $hasPsid = $names.ContainsKey('__Secure-1PSID') -or $names.ContainsKey('__Secure-3PSID') -or $names.ContainsKey('SID')
        $hasSapi = $names.ContainsKey('SAPISID') -or $names.ContainsKey('__Secure-1PAPISID') -or $names.ContainsKey('__Secure-3PAPISID')
        $hasTs   = $names.ContainsKey('__Secure-1PSIDTS') -or $names.ContainsKey('__Secure-3PSIDTS') -or $names.ContainsKey('SIDCC')
        if ($hasPsid -and $hasSapi -and $hasTs) {{
            Write-Host '      已检测到 AI Studio 主界面与完整旋转 Cookie，等待 3 秒稳定后自动同步...' -ForegroundColor Green
            Start-Sleep -Seconds 3
            $autoDetected = $true
            break
        }}
    }} catch {{}}
}}

while ($true) {{
    try {{
        $snap = Collect-CleanGoogleCookies $wsUrl
        if ($snap.list.Count -eq 0) {{
            Write-Host '[提示] 尚未读到核心 Google Cookie，请确认已在浏览器中完成登录进入 AI Studio 聊天界面。' -ForegroundColor Yellow
        }} else {{
            $resp = Push-Cookies $snap
            Write-Host ''
            Write-Host "🎉 同步成功！共自动识别入库 $($resp.imported_count) 个 Google 账号：" -ForegroundColor Green
            foreach ($acc in $resp.accounts) {{
                Write-Host "   - $($acc.name) | $($acc.email) | 订阅档位: $($acc.tier)" -ForegroundColor Green
            }}
            Write-Host ''
            Write-Host '现在可以关闭登录浏览器与本窗口，回到 /admin 页面刷新即可看到账号！' -ForegroundColor Yellow
            Read-Host '按回车退出'
            exit 0
        }}
    }} catch {{
        Write-Host "[同步失败] $($_.Exception.Message)" -ForegroundColor Red
        if ($_.ErrorDetails -and $_.ErrorDetails.Message) {{
            Write-Host $_.ErrorDetails.Message -ForegroundColor Red
        }}
    }}
    $ans = Read-Host '请在浏览器中确保已进入 AI Studio 对话页（如有服务条款弹窗请点同意），按回车立即重试（输入 q 退出）'
    if ($ans -eq 'q') {{ exit 1 }}
}}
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
