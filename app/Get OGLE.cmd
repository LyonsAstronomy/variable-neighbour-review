@echo off
setlocal
cd /d "%~dp0"
set "PYLAUNCHER_ALLOW_INSTALL="
if exist "runtime\python.exe" (
  "runtime\python.exe" -I -B get_ogle.py
  goto done
)
where py.exe >nul 2>nul
if errorlevel 1 (
  python.exe -I -B bootstrap.py --ogle
) else (
  py.exe -3.15 -I -B bootstrap.py --ogle
)
:done
set "rc=%errorlevel%"
pause
exit /b %rc%
