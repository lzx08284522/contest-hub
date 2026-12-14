const CACHE_NAME = "contest-hub-static-v2";
const STATIC_ASSETS = [
  "./dashboard.html",
  "./favorites.html",
  "./favorites.js",
  "./shell.js",
  "./design-system.css",
  "./data/contests.json",
  "./data/status.json",
  "./index.html",
  "./calendar.html",
  "./settings.html",
  "./style.css",
  "./app.js",
  "./calendar.js",
  "./recommend.js",
  "./theme.js",
  "./manifest.json",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k.startsWith("contest-hub-static-") && k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  const url = new URL(req.url);

  // 嚴格排除非 GET、敏感學習歷程頁面、上傳照片與私人 PDF，絕不快取
  if (
    req.method !== "GET" ||
    url.origin !== self.location.origin ||
    url.search ||
    url.pathname.includes("/admin") ||
    url.pathname.includes("/api/") ||
    !STATIC_ASSETS.some(path => new URL(path, self.registration.scope).pathname === url.pathname) ||
    url.pathname.includes("/portfolio") ||
    url.pathname.includes("/uploads") ||
    url.pathname.endsWith(".pdf")
  ) {
    return;
  }

  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res.ok && url.origin === self.location.origin) {
          const clone = res.clone();
          caches.open(CACHE_NAME).then((c) => c.put(req, clone)).catch(() => {});
        }
        return res;
      })
      .catch(async () => (await caches.open(CACHE_NAME)).match(req))
  );
});
