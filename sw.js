/* Gamer's Calendar – service worker.
   Rete prima di tutto: la pagina mostra sempre i dati più recenti; la copia salvata serve solo senza connessione. */
var CACHE = "gd-calendar-" + self.registration.scope;
var FAVS = "gd-favs-" + self.registration.scope; // file dei preferiti preparato dalla pagina (Calendario Apple)
var CORE = ["./", "games.json", "meta.json", "changelog.json", "manifest.webmanifest", "icons/icon-192.png"];

self.addEventListener("install", function (e) {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(CORE); }).catch(function () { }));
});

self.addEventListener("activate", function (e) {
  e.waitUntil(caches.open(FAVS).then(function (c) {
    return c.put(new URL("preferiti/.ok", self.registration.scope).href, new Response("ok"));
  }).catch(function () { }).then(function () { return self.clients.claim(); }));
});

self.addEventListener("fetch", function (e) {
  var req = e.request;
  if (req.method !== "GET") return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin || url.href.indexOf(self.registration.scope) !== 0) return;
  var rel = url.href.slice(self.registration.scope.length);
  if (/^preferiti\/[^/?]+\.ics/.test(rel)) {
    e.respondWith(caches.open(FAVS).then(function (c) { return c.match(req, { ignoreSearch: true }); }).then(function (m) { return m || fetch(req); }));
    return;
  }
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
