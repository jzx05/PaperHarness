@echo off
setlocal
set "ROOT=%~dp0"
set "FIGO_HOME=%ROOT%data"
set "FIGO_CHECKOUT=%ROOT%"
set "FIGO_BIN=%ROOT%bin\figo.cmd"
set "FIGO_PI=%ROOT%bin\pi.cmd"
set "PLAYWRIGHT_BROWSERS_PATH=%ROOT%browsers"
set "PI_CODING_AGENT_DIR=%ROOT%pi-agent"
set "PYTHONUTF8=1"
set "PATH=%ROOT%bin;%PATH%"
call "%ROOT%bin\figo.cmd" doctor %*
pause
