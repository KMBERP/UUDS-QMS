@echo off
setlocal enabledelayedexpansion

:: ══════════════════════════════════════════════════════════════
::  UUDS QMS Portal — silent office launcher (Waitress)
::  Double-click run_qms_portal_hidden.vbs  (no black CMD window)
::  Or run this .bat once to test with visible log.
:: ══════════════════════════════════════════════════════════════

set PORT=8008
pushd "%~dp0.."
set "PROJECT_DIR=%CD%"
popd
set PYTHON_QMS=%PROJECT_DIR%\venv\Scripts\python.exe
set LOG_DIR=%PROJECT_DIR%\logs
set LOG_FILE=%LOG_DIR%\qms_launcher.log

if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

:: ── Log helper ───────────────────────────────────────────────
call :log "========== QMS LAUNCHER STARTED =========="

:: ── Verify venv ──────────────────────────────────────────────
if not exist "%PYTHON_QMS%" (
  call :log "ERROR: venv missing at %PYTHON_QMS%"
  echo ERROR: QMS venv not found.
  echo Expected: %PYTHON_QMS%
  echo Create venv and install requirements first.
  pause
  exit /b 1
)

:: ── Detect LAN IP (192.168.x.x) ──────────────────────────────
set FINAL_IP=
for /f "usebackq tokens=*" %%a in (`powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -like '192.168.*' } | Select-Object -First 1).IPAddress"`) do set FINAL_IP=%%a
if "!FINAL_IP!"=="" (
  for /f "usebackq tokens=*" %%a in (`powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } | Select-Object -First 1).IPAddress"`) do set FINAL_IP=%%a
)
if "!FINAL_IP!"=="" set FINAL_IP=127.0.0.1
call :log "Detected IP: !FINAL_IP!"

:: ── Free port 8008 if already in use ─────────────────────────
powershell -NoProfile -Command ^
  "$p=%PORT%; Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }" >nul 2>&1
timeout /t 1 >nul

:: ── Environment for Django security host list ────────────────
set DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost,!FINAL_IP!
set DJANGO_DEBUG=1
call :log "ALLOWED_HOSTS=%DJANGO_ALLOWED_HOSTS%"

:: ── Ensure waitress is available ─────────────────────────────
"%PYTHON_QMS%" -c "import waitress" >nul 2>&1
if errorlevel 1 (
  call :log "Installing waitress..."
  "%PYTHON_QMS%" -m pip install waitress --quiet
)

:: ── Start Waitress in background (no new console, ever) ───────
:: Working directory must be project root (wsgi module path)
:: PowerShell's Start-Process -WindowStyle Hidden creates the process
:: with the real "no console" flag, unlike "start /b" which can still
:: flash a window briefly on some Windows/AV configurations.
cd /d "%PROJECT_DIR%"
powershell -NoProfile -WindowStyle Hidden -Command ^
  "Start-Process -FilePath '%PYTHON_QMS%' -ArgumentList '-m waitress --host=0.0.0.0 --port=%PORT% --threads=6 uudsqms.wsgi:application' -WorkingDirectory '%PROJECT_DIR%' -WindowStyle Hidden -RedirectStandardOutput '%LOG_DIR%\waitress_out.log' -RedirectStandardError '%LOG_DIR%\waitress_err.log'"
call :log "Waitress start requested on 0.0.0.0:%PORT% (hidden)"

:: ── Wait until port is listening ─────────────────────────────
set /a tries=0
:waitloop
timeout /t 1 >nul
set /a tries+=1
powershell -NoProfile -Command "try { (New-Object Net.Sockets.TcpClient('127.0.0.1',%PORT%)).Close(); exit 0 } catch { exit 1 }" >nul 2>&1
if errorlevel 1 (
  if !tries! GEQ 30 (
    call :log "ERROR: Server did not start within 30s"
    echo QMS Portal failed to start. See log: %LOG_FILE%
    pause
    exit /b 1
  )
  goto waitloop
)
call :log "Server is UP on port %PORT%"

:: ── Open browser (Edge app-style if available) ───────────────
set "EDGE_PATH=C:\Program Files\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE_PATH%" set "EDGE_PATH=C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
set "URL=http://!FINAL_IP!:%PORT%"
if exist "%EDGE_PATH%" (
  start "" "%EDGE_PATH%" --app=!URL! --start-maximized --window-position=0,0
) else (
  start "" "!URL!"
)
call :log "Opened browser: !URL!"

:: --start-maximized is unreliable when combined with --app in Chromium/Edge,
:: so force-maximize the window shortly after it appears.
timeout /t 2 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0maximize_window.ps1" >nul 2>&1
call :log "Forced window maximize"
call :log "Launcher finished."

:: If started via hidden VBS, exit silently. If double-clicked .bat, short message.
echo.
echo UUDS QMS Portal is running.
echo Team URL: http://!FINAL_IP!:%PORT%
echo Log: %LOG_FILE%
echo.
echo Keep this PC on. Do not close Python/Waitress from Task Manager.
echo To stop: run stop_qms_portal.bat
timeout /t 4 >nul
exit /b 0

:log
echo [%date% %time%] %~1>> "%LOG_FILE%"
goto :eof
