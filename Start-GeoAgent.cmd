@echo off
setlocal
pushd "%~dp0" || exit /b 1
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1" %*
set "rc=%errorlevel%"
if not "%rc%"=="0" (
  echo GeoAgent stopped. Review the error above and see README.md.
  if "%~1"=="" pause
)
popd
exit /b %rc%
