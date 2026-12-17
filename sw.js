/* Offline support: the first visit (with internet) saves the whole show on the device; after that it opens with no internet.
   Raise VERSION whenever any file changes so devices pick up the new files the next time they are online. */
var VERSION = 'lcda-button-v15';
var FILES = [
  './', 'index.html', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png', 'logo.png', 'skyline.png',
  'vendor/face-api.compat.js', 'vendor/mqtt.min.js', 'vendor/qrcode.js', 'remote.html', 'vendor/model-embedded.js', 'vendor/model/tiny_face_detector_model-weights_manifest.json', 'vendor/model/tiny_face_detector_model.bin',
  'fonts/sora-latin-600-normal.woff2', 'fonts/sora-latin-700-normal.woff2', 'fonts/sora-latin-800-normal.woff2',
  'fonts/dm-sans-latin-400-normal.woff2', 'fonts/dm-sans-latin-500-normal.woff2', 'fonts/dm-sans-latin-700-normal.woff2',
  'audio/scan.mp3', 'audio/scanning.mp3', 'audio/confirm.mp3', 'audio/complete.mp3', 'audio/approach.mp3', 'audio/ident.mp3',
  'video/before-loop.mp4', 'video/before-scan.mp4', 'video/after.mp4', 'video/after-loop.mp4'
];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(VERSION).then(function (c) {
    var failed = 0;
    return Promise.all(FILES.map(function (f) {
      return fetch(f, { cache: 'reload' }).then(function (r) { if (!r.ok) throw 0; return c.put(f, r); }).catch(function () { failed++; });
    })).then(function () { return failed; });
  }).then(function (failed) { self.skipWaiting(); return notify(failed ? 'partial' : 'ready'); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (ks) { return Promise.all(ks.filter(function (k) { return k !== VERSION && k.indexOf('lcda-button-') === 0; }).map(function (k) { return caches.delete(k); })); }).then(function () { return self.clients.claim(); }));
});

function notify(msg) { return self.clients.matchAll({ includeUncontrolled: true }).then(function (cs) { cs.forEach(function (c) { c.postMessage({ lcdaCache: msg }); }); }); }

// answer a video/audio Range request from a cached full response
function ranged(req, res) {
  var h = req.headers.get('range');
  if (!h || !res || res.status !== 200) return Promise.resolve(res);
  var m = /bytes=(\d*)-(\d*)/.exec(h);
  if (!m) return Promise.resolve(res);
  return res.arrayBuffer().then(function (buf) {
    var size = buf.byteLength, start, end;
    if (m[1] === '') { start = Math.max(0, size - parseInt(m[2], 10)); end = size - 1; }
    else { start = parseInt(m[1], 10); end = m[2] ? Math.min(parseInt(m[2], 10), size - 1) : size - 1; }
    if (start >= size || start > end) return new Response(null, { status: 416, headers: { 'Content-Range': 'bytes */' + size } });
    return new Response(buf.slice(start, end + 1), { status: 206, headers: { 'Content-Type': res.headers.get('Content-Type') || 'application/octet-stream', 'Content-Length': String(end - start + 1), 'Content-Range': 'bytes ' + start + '-' + end + '/' + size, 'Accept-Ranges': 'bytes' } });
  });
}

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== location.origin) return;
  var isPage = req.mode === 'navigate' || /\/index\.html$/.test(url.pathname) || url.pathname.slice(-1) === '/';
  if (isPage) {
    // page: try the network briefly (so updates arrive when online), otherwise use the saved copy
    e.respondWith(new Promise(function (resolve) {
      var done = false;
      var timer = setTimeout(function () { fromCache().then(function (r) { if (r && !done) { done = true; resolve(r); } }); }, 2500);
      function fromCache() { return caches.match('index.html', { ignoreSearch: true }); }
      fetch(req, { cache: 'no-cache' }).then(function (r) { if (!done) { done = true; clearTimeout(timer); resolve(r); caches.open(VERSION).then(function (c) { c.put('index.html', r.clone()); }); } }).catch(function () { clearTimeout(timer); fromCache().then(function (r) { if (!done) { done = true; resolve(r || Response.error()); } }); });
    }));
    return;
  }
  e.respondWith(caches.match(req, { ignoreSearch: true }).then(function (hit) {
    if (hit) return ranged(req, hit);
    return fetch(req).catch(function () { return Response.error(); });
  }));
});
