@echo off
setlocal
set PORT=8008
echo Stopping UUDS QMS Portal on port %PORT% ...
powershell -NoProfile -Command ^
  "$p=%PORT%; Get-NetTCPConnection -LocalPort $p -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }"
echo Done.
timeout /t 2 >nul
