#!/bin/bash
# Opens the Mobile LCDA launch page full screen in Chrome (or Edge). No internet needed.
# If Python 3 is available it also starts the phone remote control (see READ ME FIRST.txt).
# To quit: press Command+Q in the browser, then close this window.
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
PROFILE="${TMPDIR:-/tmp}/lcda-launch-profile"
APPNAME=""
for APP in "Google Chrome" "Microsoft Edge" "Chromium"; do
  if [ -d "/Applications/$APP.app" ]; then APPNAME="$APP"; break; fi
done
if [ -z "$APPNAME" ]; then
  echo "Could not find Google Chrome or Microsoft Edge in Applications. Please install Chrome and run this again."
  read -n 1 -s -r -p "Press any key to close"; exit 1
fi
if command -v python3 >/dev/null 2>&1 && python3 --version >/dev/null 2>&1; then
  python3 server.py &
  SPID=$!
  trap 'kill $SPID 2>/dev/null' EXIT
  sleep 2
  open -na "$APPNAME" --args --user-data-dir="$PROFILE" --kiosk --no-first-run --no-default-browser-check --disable-infobars --noerrdialogs --disable-session-crashed-bubble --disable-features=Translate --overscroll-history-navigation=0 --use-fake-ui-for-media-stream --autoplay-policy=no-user-gesture-required "http://localhost:8765/index.html?remote"
  wait $SPID
else
  echo "Python 3 was not found, so the phone remote control is off. The show itself will still run."
  open -na "$APPNAME" --args --user-data-dir="$PROFILE" --kiosk --no-first-run --no-default-browser-check --disable-infobars --noerrdialogs --disable-session-crashed-bubble --disable-features=Translate --overscroll-history-navigation=0 --use-fake-ui-for-media-stream --autoplay-policy=no-user-gesture-required "file://${DIR// /%20}/index.html"
  sleep 6
fi
