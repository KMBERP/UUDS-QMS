@echo off
setlocal
set PORT=8008

echo ============================================================
echo   Stopping UUDS QMS Portal (Port %PORT%)...
echo ============================================================

for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":%PORT% "') do (
    taskkill /F /PID %%a >nul 2>&1
)

powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort %PORT% -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }" >nul 2>&1

echo.
echo UUDS QMS Portal has been stopped.
ping -n 3 127.0.0.1 >nul
exit /b 0
