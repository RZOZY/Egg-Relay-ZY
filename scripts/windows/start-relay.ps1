# Windows 本地一键无窗口拉起与恢复脚本（读取同目录 .env）
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path))
$envFile = Join-Path $root '.env'
if (Test-Path $envFile) {
    Get-Content -LiteralPath $envFile | ForEach-Object {
        if ($_ -match '^([^#=]+)=(.*)$') {
            [Environment]::SetEnvironmentVariable($matches[1].Trim(), $matches[2].Trim(), 'Process')
        }
    }
}

$tsExe = 'C:\Program Files\Tailscale\tailscale.exe'
if (Test-Path $tsExe) {
    & $tsExe up --unattended | Out-Null
    Write-Host '[1/3] Tailscale 已就绪' -ForegroundColor Green
}

$si = New-CimInstance -ClassName Win32_ProcessStartup -Property @{ ShowWindow = [uint16]0 } -ClientOnly
$pyw = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $pyw) { $pyw = (Get-Command python.exe).Source }

$fwd = Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" | Where-Object { $_.CommandLine -like '*ts_forward.py*' }
if (-not $fwd) {
    Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
        CommandLine = "`"$pyw`" `"$root\keeper\ts_forward.py`""
        CurrentDirectory = $root
        ProcessStartupInformation = $si
    } | Out-Null
}
Write-Host '[2/3] Tailscale 端口转发已就绪' -ForegroundColor Green

$ka = Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" | Where-Object { $_.CommandLine -like '*instabox_keepalive.py*' }
if (-not $ka) {
    Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
        CommandLine = "`"$pyw`" `"$root\keeper\instabox_keepalive.py`""
        CurrentDirectory = $root
        ProcessStartupInformation = $si
    } | Out-Null
}
Write-Host '[3/3] InstaBox 保活守护已就绪' -ForegroundColor Green
