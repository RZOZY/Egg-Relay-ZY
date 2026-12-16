@echo off
setlocal
title AI Studio Proxy
cd /d "%~dp0"

rem ---- already running? just open the console ----
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8080/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } else { exit 1 } } catch { exit 1 }"
if %errorlevel%==0 goto already_running

rem ---- open the web console a bit after startup ----
start "" powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 12; Start-Process 'http://localhost:8080'"

echo ================================================
echo  AI Studio Proxy - starting...
echo  Console : http://localhost:8080
echo  Stop    : press Ctrl+C in this window
echo ================================================
call "%~dp0start.bat"
goto end

:already_running
echo [aistudio-api] service already running, opening console...
start "" "http://localhost:8080"
ping -n 3 127.0.0.1 >nul
exit /b 0

:end
endlocal
