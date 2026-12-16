$ErrorActionPreference = 'Stop'

# 路径全部从脚本自身位置推导，避免在脚本里写中文路径（编码问题）
$root   = Split-Path -Parent $PSScriptRoot
$target = Join-Path $root 'start-gui.bat'
$icon   = Join-Path $root 'aistudio.ico'
$name   = 'AI Studio Proxy'

if (-not (Test-Path -LiteralPath $target)) { throw "launcher missing: $target" }

$shell = New-Object -ComObject WScript.Shell

function New-LauncherShortcut([string]$path) {
    $dir = Split-Path -Parent $path
    if (-not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
    $sc = $shell.CreateShortcut($path)
    $sc.TargetPath       = $target
    $sc.WorkingDirectory = $root
    $sc.Description      = 'AI Studio Proxy - Gemini gateway (http://localhost:8080)'
    $sc.WindowStyle      = 1
    if (Test-Path -LiteralPath $icon) { $sc.IconLocation = "$icon,0" }
    $sc.Save()
    Write-Host "created: $path"
}

$programs = [Environment]::GetFolderPath('Programs')
$desktop  = [Environment]::GetFolderPath('Desktop')

New-LauncherShortcut (Join-Path $programs "$name.lnk")
New-LauncherShortcut (Join-Path $desktop  "$name.lnk")

Write-Host "`n--- verify ---"
foreach ($p in @((Join-Path $programs "$name.lnk"), (Join-Path $desktop "$name.lnk"))) {
    if (Test-Path -LiteralPath $p) {
        $sc = $shell.CreateShortcut($p)
        Write-Host "OK $p"
        Write-Host "   target=$($sc.TargetPath)"
        Write-Host "   workdir=$($sc.WorkingDirectory)"
        Write-Host "   icon=$($sc.IconLocation)"
    } else {
        Write-Host "MISSING $p"
    }
}
