@echo off
rem Opens the Mobile LCDA launch page full screen in Chrome (or Edge). No internet needed.
rem If Python is installed it also starts the phone remote control (see READ ME FIRST.txt).
rem To quit: press Alt+F4, then close the black server window.
setlocal
cd /d "%~dp0"
set "BROWSER="
for %%P in ("%ProgramFiles%\Google\Chrome\Application\chrome.exe" "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" "%LocalAppData%\Google\Chrome\Application\chrome.exe" "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe") do (
  if exist %%P if not defined BROWSER set "BROWSER=%%~P"
)
if not defined BROWSER (
  echo Could not find Google Chrome or Microsoft Edge. Please install Chrome and run this again.
  pause
  exit /b 1
)
set "PROFILE=%TEMP%\lcda-launch-profile"
set "PY="
py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY (
  python --version >nul 2>nul && set "PY=python"
)
if not defined PY goto :noremote
start "LCDA remote server (close this window to stop)" cmd /k %PY% server.py
timeout /t 3 /nobreak >nul
start "" "%BROWSER%" --user-data-dir="%PROFILE%" --kiosk --no-first-run --no-default-browser-check --disable-infobars --noerrdialogs --disable-session-crashed-bubble --disable-features=Translate --overscroll-history-navigation=0 --use-fake-ui-for-media-stream --autoplay-policy=no-user-gesture-required "http://localhost:8765/index.html?remote"
exit /b 0
:noremote
echo Python was not found, so the phone remote control is off. The show itself will still run.
echo To get the remote, install Python 3 from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
set "URL=file:///%~dp0index.html"
set "URL=%URL:\=/%"
start "" "%BROWSER%" --user-data-dir="%PROFILE%" --kiosk --no-first-run --no-default-browser-check --disable-infobars --noerrdialogs --disable-session-crashed-bubble --disable-features=Translate --overscroll-history-navigation=0 --use-fake-ui-for-media-stream --autoplay-policy=no-user-gesture-required "%URL%"
timeout /t 8 >nul
