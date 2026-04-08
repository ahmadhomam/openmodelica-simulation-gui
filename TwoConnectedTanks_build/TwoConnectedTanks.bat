@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "PATH=%SCRIPT_DIR%;%PATH%"
set "ERRORLEVEL="
call "%SCRIPT_DIR%TwoConnectedTanks.exe" %*
set "RESULT=%ERRORLEVEL%"
endlocal & exit /b %RESULT%
