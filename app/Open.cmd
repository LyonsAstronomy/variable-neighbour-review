@echo off
setlocal
cd /d "%~dp0"
set "PYLAUNCHER_ALLOW_INSTALL="
if exist "runtime\python.exe" (
  "runtime\python.exe" -I -B start.py %*
  goto done
)
where py.exe >nul 2>nul
if errorlevel 1 (
  python.exe -I -B bootstrap.py %*
) else (
  py.exe -3.15 -I -B bootstrap.py %*
)
:done
set "rc=%errorlevel%"
if not "%rc%"=="0" pause
exit /b %rc%
