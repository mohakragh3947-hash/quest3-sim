/* ------------------------------------------------------------------ */
/*  Quest 3 · Horizon OS sim — service worker                          */
/*                                                                     */
/*  • install-to-home-screen companion (PWA manifest lives at          */
/*    /manifest.webmanifest)                                           */
/*  • offline app shell: navigations are network-first with the last   */
/*    good HTML cached as fallback, so a redeploy is picked up the     */
/*    moment the device is online — and the app still boots offline    */
/*  • immutable assets (hashed /_next/static, /img, /icons) and the    */
/*    self-hosted MediaPipe model + WASM (~27 MB) are cached on        */
/*    first use, cache-first — hand tracking keeps working offline     */
/*    and repeat launches skip the big download                        */
/*                                                                     */
/*  Cache versioning: bump VERSION to invalidate every cache on the    */
/*    next activate (old-prefixed caches are deleted automatically).     */
/* ------------------------------------------------------------------ */

const VERSION = "q3-v1";
const SHELL_CACHE = `${VERSION}-shell`;
const ASSET_CACHE = `${VERSION}-assets`;
const MP_CACHE = `${VERSION}-mediapipe`;
const OFFLINE_URL = "/";

self.addEventListener("install", (event) => {
  event.waitUntil(
    (async () => {
      /* warm the offline shell; a failed warm-up must not block install */
      try {
        const cache = await caches.open(SHELL_CACHE);
        await cache.add(new Request(OFFLINE_URL, { cache: "reload" }));
      } catch {
        /* offline at install time — the shell gets cached on first fetch */
      }
      await self.skipWaiting();
    })()
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const keys = await caches.keys();
      await Promise.all(
        keys.filter((k) => !k.startsWith(VERSION)).map((k) => caches.delete(k))
      );
      await self.clients.claim();
    })()
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  /* only same-origin GETs are intercepted — YouTube iframes, CDN
     fallbacks and everything cross-origin pass straight through */
  if (url.origin !== self.location.origin) return;

  /* --- navigations: network-first, cached shell when offline --- */
  if (req.mode === "navigate") {
    event.respondWith(
      (async () => {
        try {
          const fresh = await fetch(req);
          const cache = await caches.open(SHELL_CACHE);
          cache.put(OFFLINE_URL, fresh.clone());
          return fresh;
        } catch {
          const cache = await caches.open(SHELL_CACHE);
          const hit = await cache.match(OFFLINE_URL, { ignoreSearch: true });
          if (hit) return hit;
          return new Response(
            "<!doctype html><title>Offline</title><body style=\"background:#05060a;color:#9fb4d8;font:16px system-ui;display:grid;place-items:center;height:100vh;margin:0\">Quest 3 Sim is offline — relaunch once the network returns.</body>",
            { headers: { "Content-Type": "text/html; charset=utf-8" } }
          );
        }
      })()
    );
    return;
  }

  /* --- MediaPipe model + WASM (large, immutable): cache-first --- */
  if (url.pathname.startsWith("/mediapipe/")) {
    event.respondWith(
      (async () => {
        const cache = await caches.open(MP_CACHE);
        const hit = await cache.match(req, { ignoreVary: true });
        if (hit) return hit;
        try {
          const res = await fetch(req);
          if (res.ok && res.status === 200) cache.put(req, res.clone());
          return res;
        } catch {
          return Response.error();
        }
      })()
    );
    return;
  }

  /* --- immutable static assets: cache-first (never change in place) ---
     hashed Next chunks, bundled imagery, PWA icons */
  const immutable =
    url.pathname.startsWith("/_next/static/") ||
    url.pathname.startsWith("/img/") ||
    url.pathname.startsWith("/icons/");

  /* --- everything else same-origin: stale-while-revalidate --- */
  event.respondWith(
    (async () => {
      const cache = await caches.open(ASSET_CACHE);
      const hit = await cache.match(req, { ignoreVary: true });
      if (hit && immutable) return hit;
      if (hit) {
        /* refresh in the background; the stale copy serves immediately */
        event.waitUntil(
          fetch(req)
            .then((res) => {
              if (res.ok) cache.put(req, res.clone());
            })
            .catch(() => {})
        );
        return hit;
      }
      try {
        const res = await fetch(req);
        if (res.ok && res.status === 200) cache.put(req, res.clone());
        return res;
      } catch {
        return Response.error();
      }
    })()
  );
});
