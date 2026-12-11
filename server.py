#!/usr/bin/env python3
"""Mobile LCDA launch - local server with phone remote control.
Serves this folder to the browser on this computer and lets a phone on the same Wi-Fi send commands.
No internet and no extra packages needed (Python 3 standard library only).
Usage:  python3 server.py [--port 8765] [--pin 1234]
"""
import argparse, json, mimetypes, os, socket, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
mimetypes.add_type('video/mp4', '.mp4'); mimetypes.add_type('audio/mpeg', '.mp3'); mimetypes.add_type('font/woff2', '.woff2')
mimetypes.add_type('text/javascript', '.js')

cond = threading.Condition()
commands = []          # (id, json string)
state = {}             # last state reported by the show page
state_time = 0.0
PIN = None


def lan_ips():
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('10.255.255.255', 1)); ips.append(s.getsockname()[0]); s.close()
    except Exception:
        pass
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if not ip.startswith('127.') and ip not in ips:
                ips.append(ip)
    except Exception:
        pass
    return ips


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    server_version = 'LCDA'

    def log_message(self, *a):
        pass

    def _send(self, code, body=b'', ctype='text/plain; charset=utf-8', extra=None):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-cache')
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj).encode(), 'application/json')

    def do_HEAD(self):
        self.do_GET()

    def do_POST(self):
        global state, state_time
        path = urlparse(self.path).path
        n = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(n) if n else b''
        try:
            data = json.loads(raw or b'{}')
        except Exception:
            return self._json({'ok': False}, 400)
        if path == '/api/state':
            state = data; state_time = time.time()
            return self._json({'ok': True})
        if path == '/api/cmd':
            if PIN and self.headers.get('X-Pin') != PIN:
                return self._json({'ok': False, 'error': 'pin'}, 403)
            cmd = {k: data[k] for k in ('cmd', 'v') if k in data}
            if cmd.get('cmd') not in ('start', 'restart', 'hold', 'mute', 'vol', 'replay'):
                return self._json({'ok': False}, 400)
            with cond:
                commands.append((len(commands) + 1, json.dumps(cmd)))
                cond.notify_all()
            return self._json({'ok': True})
        self._json({'ok': False}, 404)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/api/events':
            return self._events()
        if path == '/api/state':
            return self._json({'state': state, 'age': (time.time() - state_time) if state_time else None, 'pin': bool(PIN)})
        if path == '/api/info':
            port = self.server.server_address[1]
            return self._json({'urls': ['http://%s:%d/remote' % (ip, port) for ip in lan_ips()] or ['http://localhost:%d/remote' % port]})
        if path in ('/', ''):
            path = '/index.html'
        if path == '/remote':
            path = '/remote.html'
        self._file(path)

    def _events(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('Connection', 'keep-alive')
        self.end_headers()
        last = len(commands)
        try:
            self.wfile.write(b': hello\n\n'); self.wfile.flush()
            while True:
                with cond:
                    if len(commands) <= last:
                        cond.wait(10)
                    new = commands[last:]
                    last = len(commands)
                if new:
                    for _id, c in new:
                        self.wfile.write(('data: %s\n\n' % c).encode())
                else:
                    self.wfile.write(b': ping\n\n')
                self.wfile.flush()
        except Exception:
            pass

    def _file(self, rel):
        full = os.path.normpath(os.path.join(ROOT, rel.lstrip('/').replace('/', os.sep)))
        if not full.startswith(ROOT + os.sep) or not os.path.isfile(full) or os.path.basename(full) in ('server.py',):
            return self._send(404, b'not found')
        size = os.path.getsize(full)
        ctype = mimetypes.guess_type(full)[0] or 'application/octet-stream'
        if ctype.startswith('text/') or ctype.endswith('javascript'):
            ctype += '; charset=utf-8'
        start, end, code = 0, size - 1, 200
        rng = self.headers.get('Range')
        if rng and rng.startswith('bytes='):
            try:
                a, b = rng[6:].split(',')[0].split('-')
                if a == '':
                    start = max(0, size - int(b))
                else:
                    start = int(a)
                    if b:
                        end = min(int(b), size - 1)
                if start > end or start >= size:
                    return self._send(416, b'', extra={'Content-Range': 'bytes */%d' % size})
                code = 206
            except Exception:
                start, end, code = 0, size - 1, 200
        length = end - start + 1
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(length))
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Cache-Control', 'no-cache')
        if code == 206:
            self.send_header('Content-Range', 'bytes %d-%d/%d' % (start, end, size))
        self.end_headers()
        if self.command == 'HEAD':
            return
        try:
            with open(full, 'rb') as f:
                f.seek(start)
                left = length
                while left > 0:
                    chunk = f.read(min(65536, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass


def main():
    global PIN
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--pin', default=None, help='optional PIN the phone must enter')
    a = ap.parse_args()
    PIN = a.pin
    srv = None
    for port in range(a.port, a.port + 20):
        try:
            srv = ThreadingHTTPServer(('0.0.0.0', port), H); srv.daemon_threads = True; break
        except OSError:
            continue
    if not srv:
        print('Could not open a port. Close other programs and try again.'); sys.exit(1)
    port = srv.server_address[1]
    urls = ['http://%s:%d/remote' % (ip, port) for ip in lan_ips()] or ['(no network found)']
    print('=' * 60)
    print(' Mobile LCDA launch is running.')
    print(' Show page (this computer): http://localhost:%d/index.html?remote' % port)
    print()
    print(' PHONE REMOTE - open this on a phone on the same Wi-Fi:')
    for u in urls:
        print('     ' + u)
    if PIN:
        print(' PIN: ' + PIN)
    print()
    print(' (You can also press the I key on the show screen to see this address.)')
    print(' Close this window to stop.')
    print('=' * 60)
    sys.stdout.flush()
    try:
        with open(os.path.join(ROOT, 'remote-address.txt'), 'w') as f:
            f.write('\n'.join(urls) + '\n')
    except Exception:
        pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
