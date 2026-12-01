/* Gamer's Calendar – service worker.
   Rete prima di tutto: la pagina mostra sempre i dati più recenti; la copia salvata serve solo senza connessione. */
var CACHE = "gd-calendar-" + self.registration.scope;
var CORE = ["./", "games.json", "meta.json", "changelog.json", "manifest.webmanifest", "icons/icon-192.png"];

self.addEventListener("install", function (e) {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(CORE); }).catch(function () { }));
});

self.addEventListener("activate", function (e) { e.waitUntil(self.clients.claim()); });

self.addEventListener("fetch", function (e) {
  var req = e.request;
  if (req.method !== "GET") return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin || url.href.indexOf(self.registration.scope) !== 0) return;
  if (/\.ics$/.test(url.pathname)) return; // i file per il Calendario Apple vanno sempre presi dalla rete
  e.respondWith(
    fetch(req).then(function (res) {
      if (res && res.ok) { var copy = res.clone(); caches.open(CACHE).then(function (c) { c.put(req, copy); }); }
      return res;
    }).catch(function () {
      return caches.open(CACHE).then(function (c) {
        return c.match(req, { ignoreSearch: true }).then(function (m) {
          return m || (req.mode === "navigate" ? c.match("./") : undefined) || Response.error();
        });
      });
    })
  );
});
