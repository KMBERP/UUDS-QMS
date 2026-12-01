@echo off
setlocal
title UUDS QMS Portal Launcher - UUDS Aero DWC

REM ============================================================
REM   UUDS QMS Portal - 1-Click Universal Launcher
REM   Works on any PC, any drive, any folder
REM ============================================================

cd /d "%~dp0"
set "PROJECT_DIR=%~dp0"
if "%PROJECT_DIR:~-1%"=="\" set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"

set PORT=8008
set "LOG_DIR=%PROJECT_DIR%\logs"
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"
set "LOG_FILE=%LOG_DIR%\qms_launcher.log"

echo ============================================================
echo        UUDS QMS PORTAL - UUDS AERO DWC LLC
echo        Starting System... Please wait.
echo ============================================================
echo.

REM 1. Verify / Find Python
set "PYTHON_EXE="

if exist "%PROJECT_DIR%\venv\Scripts\python.exe" (
    "%PROJECT_DIR%\venv\Scripts\python.exe" -c "import sys" >nul 2>&1
    if not errorlevel 1 (
        set "PYTHON_EXE=%PROJECT_DIR%\venv\Scripts\python.exe"
    )
)

if not "%PYTHON_EXE%"=="" goto python_ready

echo [INFO] Local venv not found or needs setup for this PC.
echo [INFO] Searching for Python on this system...

set "SYS_PYTHON="
where python >nul 2>&1
if not errorlevel 1 (
    for /f "tokens=*" %%i in ('where python') do (
        if not defined SYS_PYTHON set "SYS_PYTHON=%%i"
    )
)

if not defined SYS_PYTHON (
    where py >nul 2>&1
    if not errorlevel 1 set "SYS_PYTHON=py"
)

if not defined SYS_PYTHON (
    echo.
    echo [ERROR] Python is not installed on this computer!
    echo Please install Python (version 3.10 or higher) from https://www.python.org/
    echo During installation, remember to check "Add Python to PATH".
    echo.
    pause
    exit /b 1
)

echo [INFO] Using Python: %SYS_PYTHON%
echo [INFO] Creating local virtual environment (one-time setup)...
"%SYS_PYTHON%" -m venv "%PROJECT_DIR%\venv"
if errorlevel 1 (
    echo [ERROR] Could not create virtual environment.
    pause
    exit /b 1
)

set "PYTHON_EXE=%PROJECT_DIR%\venv\Scripts\python.exe"
echo [INFO] Installing required dependencies (one-time setup)...
"%PYTHON_EXE%" -m pip install --upgrade pip --quiet
"%PYTHON_EXE%" -m pip install -r "%PROJECT_DIR%\requirements.txt" --quiet
"%PYTHON_EXE%" -m pip install waitress --quiet

:python_ready
echo [INFO] Python environment ready.

REM 2. Ensure waitress is installed
"%PYTHON_EXE%" -c "import waitress" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing waitress server...
    "%PYTHON_EXE%" -m pip install waitress --quiet
)

REM 3. Database migrations check
echo [INFO] Verifying database structure...
"%PYTHON_EXE%" "%PROJECT_DIR%\manage.py" migrate --noinput >nul 2>&1

REM 4. Detect IP Address
set FINAL_IP=
for /f "usebackq tokens=*" %%a in (`powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -like '192.168.*' -or $_.IPAddress -like '10.*' } | Select-Object -First 1).IPAddress"`) do set FINAL_IP=%%a
if "%FINAL_IP%"=="" (
    for /f "usebackq tokens=*" %%a in (`powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } | Select-Object -First 1).IPAddress"`) do set FINAL_IP=%%a
)
if "%FINAL_IP%"=="" set FINAL_IP=127.0.0.1

REM 5. Free port 8008 if occupied
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":%PORT% "') do (
    taskkill /F /PID %%a >nul 2>&1
)
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort %PORT% -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }" >nul 2>&1
ping -n 2 127.0.0.1 >nul

REM 6. Launch Server (Waitress) in background
echo [INFO] Starting QMS application server on port %PORT%...
powershell -NoProfile -WindowStyle Hidden -Command "Start-Process -FilePath '%PYTHON_EXE%' -ArgumentList '-m waitress --host=0.0.0.0 --port=%PORT% --threads=6 uudsqms.wsgi:application' -WorkingDirectory '%PROJECT_DIR%' -WindowStyle Hidden -RedirectStandardOutput '%LOG_DIR%\waitress_out.log' -RedirectStandardError '%LOG_DIR%\waitress_err.log'"

REM 7. Wait for server to respond
set /a tries=0
:waitloop
ping -n 2 127.0.0.1 >nul
set /a tries+=1
powershell -NoProfile -Command "try { (New-Object Net.Sockets.TcpClient('127.0.0.1',%PORT%)).Close(); exit 0 } catch { exit 1 }" >nul 2>&1
if errorlevel 1 (
    if %tries% GEQ 30 (
        echo [ERROR] Server did not start within 30 seconds.
        echo Please check logs: %LOG_DIR%\waitress_err.log
        pause
        exit /b 1
    )
    goto waitloop
)

REM 8. Create desktop shortcut if missing
if exist "%PROJECT_DIR%\create_desktop_shortcut.ps1" (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%PROJECT_DIR%\create_desktop_shortcut.ps1" >nul 2>&1
)

REM 9. Open browser
set "LOCAL_URL=http://localhost:%PORT%"
set "NETWORK_URL=http://%FINAL_IP%:%PORT%"

set "EDGE_PATH=C:\Program Files\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE_PATH%" set "EDGE_PATH=C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

if exist "%EDGE_PATH%" (
    start "" "%EDGE_PATH%" --app=%LOCAL_URL% --start-maximized
) else (
    start "" "%LOCAL_URL%"
)

echo.
echo ============================================================
echo   UUDS QMS PORTAL IS RUNNING SUCCESSFULLY!
echo ============================================================
echo   * This PC:             %LOCAL_URL%
echo   * Network / Other PCs: %NETWORK_URL%
echo.
echo   Login Credentials:
echo     Username: admin
echo     Password: UudsQms2026!
echo.
echo   To STOP the server:
echo     Double-click STOP_QMS_PORTAL.bat
echo ============================================================
echo.
echo [Portal is active in the background. Window closing in 5 seconds...]
ping -n 6 127.0.0.1 >nul
exit /b 0
