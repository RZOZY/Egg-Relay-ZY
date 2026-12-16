@echo off
REM Launcher for edge-debug.ps1
REM Kept ASCII-only: cmd.exe reads .bat in OEM codepage, Chinese here would break parsing.
REM All user-facing Chinese text lives in edge-debug.ps1 (UTF-8 with BOM).

cd /d "%~dp0"

echo.
echo Starting Edge with remote debugging port...
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0edge-debug.ps1"

echo.
echo Script finished. This window stays open so you can read the output.
pause
