# Face Scanner LCDA – START button version

Mobile LCDA launch experience with a **START** button. The camera comes on by itself and shows in the circle, but nothing starts until someone presses START (touch, mouse, Enter key, or the phone remote). Then the face-scan sequence runs, followed by the launch video. Press **Space** to return to the START screen.

- Live page (turn on Settings → Pages → main, root): `https://ruminoxq.github.io/Face-Scanner-LCDA-Button/`
- Walk-up version (starts when someone approaches): add `?auto` to the address.
- Offline use on a laptop / mini PC: see `READ ME FIRST.txt` (Start files for Windows and Mac, optional phone remote via `server.py`).
- Other options: `?mute`, `?vol=0.6`, `?debug`, `?scene`.

Not real face identification – the scan is a show.

## Offline on Android / any Chrome (hosted page)
Open the hosted page once while online (menu → Install app / Add to Home screen). It caches everything and afterwards runs with no internet. Open it once with `?button` removed or `?auto` for walk-up mode.

## Phone remote over the internet (hosted page)
Open the hosted page as `index.html?net`. Tap the small phone icon (bottom-left, idle screen) or press **I** to show a QR code. Scan it with a phone to get the remote buttons (Start, Restart, Hold, Mute, Volume, Replay).
- Uses a public MQTT relay (broker.emqx.io, then broker.hivemq.com, test.mosquitto.org). Both the screen and the phone need internet.
- Anyone who has the private room code can press the buttons. Use `?room=YOURSECRETCODE` to pick your own, and `?broker=wss://...` for your own broker.
- No internet at the venue? Use the laptop version with `server.py` (`?remote`), which works on local Wi-Fi or a phone hotspot.
