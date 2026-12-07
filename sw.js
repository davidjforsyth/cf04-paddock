// Martini offline: keeps a copy of the app and the onboard video on the phone so it works in the paddock with no signal.
// The page is fetched fresh whenever there's a connection; everything else comes from the copy. Bump V if media changes.
const V = 'martini-v1';
const CORE = ['./', 'index.html', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'media/wiscombe-onboard.jpg'];
const BIG = ['media/wiscombe-onboard.mp4'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(V)
    .then(c => c.addAll(CORE).then(() => c.addAll(BIG).catch(() => {})))
    .then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

const keep = (req, res) => { if (res && res.ok && res.status === 200) { const cp = res.clone(); caches.open(V).then(c => c.put(req, cp)); } return res; };

self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET') return;
  if (u.origin === location.origin) {
    if (/\/api\/|\/logs/.test(u.pathname)) return;                       // live data from the Pi: never from the copy
    if (r.headers.has('range')) return e.respondWith(ranged(r));          // video seeking
    if (r.mode === 'navigate' || u.pathname.endsWith('/') || u.pathname.endsWith('index.html'))
      return e.respondWith(fetch(r).then(res => keep('index.html', res)).catch(() => caches.match('index.html')));
    return e.respondWith(caches.match(r, {ignoreSearch: true}).then(hit => hit || fetch(r).then(res => keep(r, res))));
  }
  if (/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname))
    e.respondWith(caches.match(r).then(hit => hit || fetch(r).then(res => keep(r, res))));
});

// Safari only plays video in pieces (byte ranges), so slice the saved copy
async function ranged(r) {
  const hit = await caches.match(r.url, {ignoreSearch: true});
  if (!hit) return fetch(r);
  const buf = await hit.arrayBuffer(), size = buf.byteLength;
  const m = /bytes=(\d*)-(\d*)/.exec(r.headers.get('range') || '');
  let s = m && m[1] ? +m[1] : 0, end = m && m[2] ? Math.min(+m[2], size - 1) : size - 1;
  if (m && !m[1] && m[2]) { s = Math.max(0, size - +m[2]); end = size - 1; }
  return new Response(buf.slice(s, end + 1), {status: 206, headers: {
    'Content-Type': hit.headers.get('Content-Type') || 'video/mp4', 'Content-Range': `bytes ${s}-${end}/${size}`,
    'Content-Length': String(end - s + 1), 'Accept-Ranges': 'bytes'}});
}
