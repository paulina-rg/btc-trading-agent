@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "BTC_REPLAY_ROOT=%~dp0.."
set "TEMP=%BTC_REPLAY_ROOT%\.cache\historical-evaluation"
set "TMP=%TEMP%"
if not exist "%TEMP%" mkdir "%TEMP%"
if errorlevel 1 exit /b 1
pushd "%BTC_REPLAY_ROOT%\backend"
if errorlevel 1 exit /b 1
"%BTC_REPLAY_ROOT%\.venv\Scripts\python.exe" -X utf8 -m app.replay.manual %*
set "BTC_REPLAY_EXIT=%ERRORLEVEL%"
popd
exit /b %BTC_REPLAY_EXIT%
