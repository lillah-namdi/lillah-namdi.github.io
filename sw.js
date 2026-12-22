const CACHE = 'lillah-namdi-v9';
self.addEventListener('install', (e) => { self.skipWaiting(); });
self.addEventListener('activate', (e) => { e.waitUntil(self.clients.claim()); });
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  let url;
  try { url = new URL(e.request.url); } catch (err) { return; }
  if (url.origin !== self.location.origin) return;
  if (url.pathname.indexOf('/ila-alhuda/') !== 0) return;
  if (e.request.mode !== 'navigate' && !String(e.request.headers.get('accept') || '').includes('text/html')) return;
  e.respondWith(
    fetch(e.request).then((res) => {
      const ct = res.headers.get('content-type') || '';
      if (!ct.includes('text/html')) return res;
      return res.text().then((html) => {
        if (html.indexOf('/ila-alhuda/ila-nav.js') === -1) {
          const tag = '<script src="/ila-alhuda/ila-nav.js"></script>';
          const i = html.lastIndexOf('</body>');
          html = i === -1 ? html + tag : html.slice(0, i) + tag + html.slice(i);
        }
        const headers = new Headers(res.headers);
        headers.delete('content-length');
        headers.delete('content-encoding');
        return new Response(html, { status: res.status, statusText: res.statusText, headers });
      });
    }).catch(() => fetch(e.request))
  );
});
