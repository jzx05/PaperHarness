@echo off
setlocal
set "ROOT=%~dp0.."
set "PYTHONPATH=%ROOT%\site-packages"
set "PYTHONUTF8=1"
"%ROOT%\python\python.exe" -m figo %*
