@echo off
setlocal
set "ROOT=%~dp0.."
"%ROOT%\node\node.exe" "%ROOT%\pi-runtime\node_modules\@earendil-works\pi-coding-agent\dist\bundle\cli.js" %*
