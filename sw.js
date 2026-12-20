const CACHE = "bd-v1";
const ASSETS = ["style.css", "app.js", "logo.png", "logo-mark.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", (e) => {
  const r = e.request;
  if (r.method !== "GET") return;
  const u = new URL(r.url);
  const same = u.origin === location.origin;
  if (!same && u.hostname !== "cdn.jsdelivr.net") return;
  // داده‌ها و صفحه‌های ورود هرگز کش نمی‌شوند
  if (same && (r.mode === "navigate" || u.pathname.includes("/api/") || /\/(login|logout)$/.test(u.pathname))) return;
  e.respondWith(caches.open(CACHE).then(async (c) => {
    const hit = await c.match(r);
    const net = fetch(r).then((res) => { if (res.ok || res.type === "opaque") c.put(r, res.clone()); return res; }).catch(() => hit);
    return hit || net;
  }));
});
