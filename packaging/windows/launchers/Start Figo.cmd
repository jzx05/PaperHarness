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
set "NEED_KEYS="
if not exist "%FIGO_HOME%\config.toml" (
  copy /Y "%FIGO_HOME%\config.example.toml" "%FIGO_HOME%\config.toml" >nul
  set "NEED_KEYS=1"
  start "" notepad "%FIGO_HOME%\config.toml"
)
if not exist "%PI_CODING_AGENT_DIR%\models.json" (
  copy /Y "%PI_CODING_AGENT_DIR%\models.example.json" "%PI_CODING_AGENT_DIR%\models.json" >nul
  set "NEED_KEYS=1"
  start "" notepad "%PI_CODING_AGENT_DIR%\models.json"
)
if defined NEED_KEYS (
  echo.
  echo Fill in your API keys in the two files that just opened, save them,
  echo then press any key to start Figo.
  pause >nul
)
call "%ROOT%bin\pi.cmd" -e "%ROOT%pi"
