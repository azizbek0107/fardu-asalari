// Keeps the section photos (loaded from their original internet addresses, see src/lib/photos.js) on
// the device: the first visit downloads them, later visits take them from here, also offline.
// Only these photo hosts are cached; the app itself and the API always come from the network.
const CACHE = "asalari-photos-v1";
const HOSTS = ["encrypted-tbn0.gstatic.com", "www.spot.uz"];

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET" || !HOSTS.includes(new URL(request.url).hostname)) return;
  event.respondWith(
    caches.open(CACHE).then(async (cache) => {
      const hit = await cache.match(request);
      if (hit) return hit;
      const response = await fetch(request);
      // Opaque (no-CORS <img>) responses are kept too: they still display.
      if (response.ok || response.type === "opaque") cache.put(request, response.clone());
      return response;
    }),
  );
});
