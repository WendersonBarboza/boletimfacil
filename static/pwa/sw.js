const CACHE_VERSION = "boletimfacil-v8";
const STATIC_CACHE = `${CACHE_VERSION}-static`;
const PAGE_CACHE = `${CACHE_VERSION}-pages`;

const STATIC_ASSETS = [
  "/static/css/styles.css",
  "/static/js/offline.js",
  "/offline/"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    (async () => {
      const cache = await caches.open(STATIC_CACHE);
      await cache.addAll(STATIC_ASSETS);
      await self.skipWaiting();
    })()
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const keys = await caches.keys();
      await Promise.all(
        keys
          .filter((k) => !k.startsWith(CACHE_VERSION))
          .map((k) => caches.delete(k))
      );
      await self.clients.claim();
    })()
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  const url = new URL(req.url);

  if (req.method !== "GET") return;

  if (url.origin === self.location.origin && url.pathname.startsWith("/login/")) {
    event.respondWith(
      (async () => {
        try {
          return await fetch(req, { cache: "no-store" });
        } catch (e) {
          return caches.match("/offline/");
        }
      })()
    );
    return;
  }

  if (url.origin === self.location.origin && url.pathname === "/__ping__/") {
    event.respondWith(
      (async () => {
        try {
          return await fetch(req, { cache: "no-store" });
        } catch (e) {
          return new Response("", { status: 503 });
        }
      })()
    );
    return;
  }

  if (url.origin === self.location.origin && url.pathname.startsWith("/static/")) {
    event.respondWith(
      (async () => {
        const cached = await caches.match(req);
        if (cached) return cached;
        const res = await fetch(req);
        const cache = await caches.open(STATIC_CACHE);
        if (res && res.ok) {
          cache.put(req, res.clone());
        }
        return res;
      })()
    );
    return;
  }

  if (url.origin === self.location.origin) {
    event.respondWith(
      (async () => {
        const isOfflinePage = url.pathname.startsWith("/offline/");
        const cache = await caches.open(PAGE_CACHE);

        try {
          const res = await fetch(req);

          if (
            isOfflinePage &&
            res &&
            res.ok &&
            !res.redirected &&
            res.status !== 404
          ) {
            cache.put(req, res.clone());
          }

          return res;
        } catch (e) {
          if (isOfflinePage) {
            const cached = await cache.match(req);
            if (cached) return cached;
          }
          return caches.match("/offline/");
        }
      })()
    );
  }
});
