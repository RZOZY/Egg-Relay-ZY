<#
用带调试端口的 Edge 启动一个专用 profile，供网关自动读取 AI Studio Cookie。

为什么要专用 profile：
  新版 Edge/Chrome 在「默认 profile」下会忽略 --remote-debugging-port（安全限制），
  所以必须用 --user-data-dir 指向独立目录。

用法（双击或在 PowerShell 里跑）：
  .\tools\edge-debug.ps1

第一次：
  1. 脚本会打开一个独立的 Edge 窗口（不影响你日常用的 Edge）
  2. 在这个窗口里登录 aistudio.google.com
  3. 之后网关就能随时读 Cookie，不用再手动导出

注意：
  - 这个 Edge 窗口要**保持开着**，关掉了调试端口就没了
  - 专用 profile 在 %LOCALAPPDATA%\aistudio-cdp-profile
  - 端口冲突时用 -Port 改
#>

param(
    [int]$Port = 9222,
    [string]$ProfileDir = "$env:LOCALAPPDATA\aistudio-cdp-profile"
)

$ErrorActionPreference = 'Stop'

# 找 Edge
$candidates = @(
    "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
    "${env:ProgramFiles}\Microsoft\Edge\Application\msedge.exe"
)
$edge = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $edge) {
    Write-Host "找不到 Edge，请确认已安装 Microsoft Edge。" -ForegroundColor Red
    exit 1
}

# 端口占用检查
$busy = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($busy) {
    Write-Host "端口 $Port 已被占用（PID $($busy.OwningProcess)）。" -ForegroundColor Yellow
    $ans = Read-Host "要停掉它并重新开始吗？(y/N)"
    if ($ans -ne 'y') {
        Write-Host "已取消。可以用 -Port 换一个端口，例如：.\tools\edge-debug.ps1 -Port 9223"
        exit 1
    }
    Stop-Process -Id $busy.OwningProcess -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1
}

New-Item -ItemType Directory -Path $ProfileDir -Force | Out-Null

Write-Host ""
Write-Host "启动带调试端口的 Edge" -ForegroundColor Cyan
Write-Host "  Edge      : $edge"
Write-Host "  Profile   : $ProfileDir"
Write-Host "  调试端口  : $Port"
Write-Host ""

$args = @(
    "--remote-debugging-port=$Port",
    "--user-data-dir=$ProfileDir",
    "--no-first-run",
    "--no-default-browser-check",
    "https://aistudio.google.com/"
)

$proc = Start-Process -FilePath $edge -ArgumentList $args -PassThru
Write-Host "已启动，PID $($proc.Id)" -ForegroundColor Green

# 等端口就绪
$ready = $false
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Milliseconds 500
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if ($conn) { $ready = $true; break }
}

if (-not $ready) {
    Write-Host "端口 $Port 没起来，可能被安全软件拦了。" -ForegroundColor Red
    exit 1
}

try {
    $ver = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/json/version" -TimeoutSec 5
    Write-Host "调试端口就绪：$($ver.Browser)" -ForegroundColor Green
} catch {
    Write-Host "端口开着但 /json/version 没响应：$($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "接下来：" -ForegroundColor Cyan
Write-Host "  1. 在弹出的 Edge 窗口里登录 aistudio.google.com（只需要一次）"
Write-Host "  2. 打开网关后台 -> 账号管理 -> 点「自动抓取」"
Write-Host ""
Write-Host "这个窗口关掉后调试端口就没了，需要重新跑本脚本。"
Write-Host ""
