/* NizBot Pocket: lets the player start without a network. SPDX-License-Identifier: GPL-3.0-or-later
   It keeps exactly the files make_app.py wrote, nothing else: never a game, never anything from another server. */
const STAMP = "@STAMP@", OURS = "nizbot-touch-", NAME = OURS + STAMP, NOTE = "nizbot-old-pages", SUMS = {"@FILES@": ""};
// versions before 0.7.1 cannot say "A new version is ready": there this one takes over by itself. To be dropped in March 2027
const EARLY = ["2090ec4e89c0", "fe8e7e71eeaa", "c4529faec174", "3450d82c25e7", "d3afd23c465a"].map(s => OURS + s);
const at = f => new URL(f, registration.scope).href, stores = async () => (await caches.keys()).filter(n => n.startsWith(OURS) && n !== NAME);      // oldest first
const sum = async r => [...new Uint8Array(await crypto.subtle.digest("SHA-256", await r.arrayBuffer()))].map(x => x.toString(16).padStart(2, "0")).join("");

/* One file after the other, each looked at before it is put away. So a download that was cut off goes on where it stopped, what did not change
   comes from the older store, and files of two versions are never mixed, not even while a new one is just being put on the server.
   A version is ready without the engines it could not find here (most of the megabytes): they follow, one by one, or with the first game that needs one. */
const big = f => /\/cores\/.*\.data$/.test(f), order = (a, b) => /legacy/.test(b[0]) - /legacy/.test(a[0]);      // the "legacy" build is the one the player takes
async function fill(engines) {
  const mine = await caches.open(NAME), older = await Promise.all((await stores()).map(n => caches.open(n))), todo = Object.entries(SUMS).sort(order); let failed = null;
  const some = async () => {
    for (let x; x = todo.shift();) try {
      const url = at(x[0]); let got = null; if (await mine.match(url)) continue;
      for (const c of older) { const r = await c.match(url); if (r && await sum(r.clone()) === x[1]) { got = r; break; } }
      if (!got && big(x[0]) && !engines) continue;
      if (!got) { got = await fetch(new Request(url, { cache: "reload" })); if (!got.ok || await sum(got.clone()) !== x[1]) throw new Error("not the file of this version: " + x[0]); }
      await mine.put(url, got);
    } catch (e) { failed = e; }
  };
  await Promise.all(engines ? [some()] : [some(), some(), some()]); if (failed) throw failed;                // the next visit goes on from here
}
addEventListener("install", ev => ev.waitUntil(fill(false).then(stores).then(all => { if (all.some(n => EARLY.includes(n))) skipWaiting(); })));
/* The browser changes to a new version only when this one has nothing left to do. So work that can wait is let go when the page says "stop". */
let halt; const halted = new Promise(r => { halt = r; }), later = work => Promise.race([work, halted]);
addEventListener("message", ev => { if (ev.data === "now") skipWaiting(); if (ev.data === "stop") halt(); if (ev.data === "rest") ev.waitUntil(later(rest())); });         // "now" only when the player has tapped "Tap to use it"

/* A page that is open while this one takes over, perhaps in the middle of a game, goes on with the files of its own version until it is closed.
   Its store is the oldest one: whoever takes over clears away all others. */
let note = null;
const old = () => note = note || caches.match(at("pages"), { cacheName: NOTE }).then(r => r ? r.json() : { ids: [] }).catch(() => ({ ids: [] }));
const windows = async () => (await clients.matchAll({ type: "window", includeUncontrolled: true })).map(c => c.id);
addEventListener("activate", ev => ev.waitUntil((async () => {
  const all = await stores(), ids = await windows(), was = ids.length ? all[0] : undefined; note = null;
  if (was) await (await caches.open(NOTE)).put(at("pages"), new Response(JSON.stringify({ was, ids }))); else await caches.delete(NOTE);
  await Promise.all(all.filter(n => n !== was).map(n => caches.delete(n)));
})()));
async function tidy() { const o = await old(); if (!o.was) return; const now = await windows(); if (o.ids.some(i => now.includes(i))) return; note = null; await caches.delete(NOTE); await caches.delete(o.was); }
let filling = null; const rest = () => filling = filling || fill(true).catch(() => { }).finally(() => { filling = null; });
async function answer(ev) {
  const url = ev.request.url.split(/[?#]/)[0].replace(/index\.html$/, ""), o = await old(), past = ev.request.mode !== "navigate" && o.ids.includes(ev.clientId);
  const store = await caches.open(past ? o.was : NAME), there = await store.match(url); if (there) return there;
  const r = await fetch(ev.request), want = past ? null : SUMS[url.slice(registration.scope.length)];
  if (want && r.ok) { const copy = r.clone(); ev.waitUntil(sum(r.clone()).then(s => s === want && store.put(url, copy)).catch(() => { })); }
  return r;
}
addEventListener("fetch", ev => {
  if (ev.request.method !== "GET" || !ev.request.url.startsWith(registration.scope)) return;
  if (ev.request.mode === "navigate") ev.waitUntil(later(new Promise(r => setTimeout(r, 3000)).then(tidy).then(rest)));      // by then the page before this one is gone
  ev.respondWith(answer(ev));
});
