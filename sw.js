/* NizBot Pocket: lets the player start without a network. SPDX-License-Identifier: GPL-3.0-or-later
   It keeps exactly the files make_app.py wrote, nothing else: never a game, never anything from another server. */
const STAMP = "@STAMP@", NAME = "nizbot-touch-" + STAMP, FILES = ["@FILES@"];
const OURS = new Set(FILES.map(f => new URL(f, registration.scope).href));
addEventListener("install", ev => ev.waitUntil(caches.open(NAME).then(c => c.addAll(FILES.map(f => new Request(f, { cache: "reload" }))))));
addEventListener("message", ev => { if (ev.data === "now") skipWaiting(); });         // only when the player has tapped "Tap to use it"
addEventListener("activate", ev => ev.waitUntil(caches.keys().then(all => Promise.all(all.filter(n => n.startsWith("nizbot-touch-") && n !== NAME).map(n => caches.delete(n))))));
addEventListener("fetch", ev => {
  const url = ev.request.url.split(/[?#]/)[0].replace(/index\.html$/, "");
  if (ev.request.method === "GET" && OURS.has(url)) ev.respondWith(caches.open(NAME).then(c => c.match(url)).then(r => r || fetch(ev.request)));
});
