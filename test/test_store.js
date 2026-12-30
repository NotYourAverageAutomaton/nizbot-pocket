/* The games and saves kept in the browser, with made-up ones. SPDX-License-Identifier: GPL-3.0-or-later      Start as test_open.js says; it uses this address's own store and empties it first. */
const S = NizbotStore, lines = []; let bad = 0, n = 0;
const say = t => { lines.push(t); document.body.textContent = lines.join("\n"); }, ok = (what, v, d = "") => { n++; if (!v) { bad++; say(`RED ${what} | ${JSON.stringify(d)}`); } };
const fails = async (what, f, want) => { let m = "nothing"; try { await f(); } catch (x) { m = x.plain ? x.message : "NOT PLAIN: " + x; } ok(what, want.test(m), m); };
const bytes = (seed, len = 9000) => new Uint8Array(len).map((_, i) => i * seed + (i >> 5)), eq = (a, b) => !!a && a.length === b.length && a.every((x, i) => x === b[i]);
for (const d of await indexedDB.databases()) await new Promise(r => { const q = indexedDB.deleteDatabase(d.name); q.onsuccess = q.onerror = r; });
const raw = async (name, store, key, val, version, make) => { const d = await new Promise(r => { const q = indexedDB.open(name, version); q.onupgradeneeded = () => make(q.result); q.onsuccess = () => r(q.result); }); const t = d.transaction(store, val === undefined ? "readonly" : "readwrite"), s = t.objectStore(store);
  const out = await new Promise(r => { const q = val === undefined ? s.get(key) : s.put(val, key); q.onsuccess = () => r(q.result); }); d.close(); return out; };
const cart = (key, val) => raw("/data/saves", "FILE_DATA", key, val && { timestamp: new Date(), mode: 33206, contents: new Int8Array(val) }, 21, d => d.createObjectStore("FILE_DATA").createIndex("timestamp", "timestamp", { unique: false }));
const st = (key, val) => raw("EmulatorJS-states", "states", key, val, 1, d => d.createObjectStore("states"));

const nes = { name: "My game.nes", data: bytes(3) }, gb = { name: "My game.gb", data: bytes(5) }, gba = { name: "My game.gba", data: bytes(7) };
const a = await S.add(nes), b = await S.add(gb), c = await S.add(gba); ok("three new games", a.isNew && b.isNew && c.isNew && new Set([a.id, b.id, c.id]).size === 3 && /^[0-9a-f]{32}$/.test(a.id), [a, b, c]);
ok("the same game under another name is the same game", !(await S.add({ name: "Other.nes", data: bytes(3) })).isNew && (await S.games()).length === 3); ok("bytes come back", eq(await S.file(a.id), nes.data));
await S.rename(a.id, "<b>New</b> name"); const G = async id => (await S.games()).find(g => g.id === id); ok("a new name, as text, ending kept apart", (await G(a.id)).name === "<b>New</b> name" && (await G(a.id)).ext === "nes"); await S.rename(a.id, "   "); ok("an empty name changes nothing", (await G(a.id)).name === "<b>New</b> name");

// what v0.4 left behind
const o1 = bytes(11, 8192), o2 = bytes(13, 32768), s1 = bytes(17, 500); await cart("/data/saves/Nestopia/My game.srm", o1); await cart("/data/saves/mGBA/My game.srm", o2); await st("My game.nes.state", s1);
let o = await S.oldSave("My game.nes"); ok("the old save is found", eq(o.srm, o1) && eq(o.state, s1)); ok("a name with signs EmulatorJS leaves out", eq((await S.oldSave("My #game?.nes"))?.srm, o1)); ok("nobody's save is nothing", await S.oldSave("nobody.nes") === null && await S.oldSave("x.exe") === null);
await S.adopt(a.id, "nes", o); ok("copied under the checksum", eq((await cart(`/data/saves/Nestopia/${a.id}.srm`)).contents, new Int8Array(o1)) && eq(await st(`${a.id}.nes.state`), s1)); ok("EmulatorJS's own list knows the copy", (await st("?EJS_KEYS!")).includes(`${a.id}.nes.state`)); ok("the old one is untouched", eq((await cart("/data/saves/Nestopia/My game.srm")).contents, new Int8Array(o1)) && eq(await st("My game.nes.state"), s1));
await cart(`/data/saves/Nestopia/${a.id}.srm`, bytes(19, 8192)); await S.adopt(a.id, "nes", o); ok("never over a save that is there", eq((await cart(`/data/saves/Nestopia/${a.id}.srm`)).contents, new Int8Array(bytes(19, 8192))));
o = await S.oldSave("My game.gb"); await S.adopt(b.id, "gb", o); ok(".gb and .gba of one name: each its own from now on", eq((await cart(`/data/saves/mGBA/${b.id}.srm`)).contents, new Int8Array(o2)) && !await cart(`/data/saves/mGBA/${c.id}.srm`));

// the last moment
const g = await G(a.id), m = bytes(23, 700); ok("no moment yet", await S.moment(g) === null); await S.leave(g, m, bytes(2, 90)); ok("Continue finds the moment and the picture", eq(await S.moment(g), m) && eq(await S.picture(a.id), bytes(2, 90))); ok("last played comes first", (await S.games())[0].id === a.id);
await cart(`/data/saves/Nestopia/${a.id}.srm`, bytes(29, 8192)); ok("the save has moved on: the old moment is not used", await S.moment(g) === null); await S.leave(g, m, null); ok("a new moment counts, the old picture stays", eq(await S.moment(g), m) && eq(await S.picture(a.id), bytes(2, 90)));
const gc = await G(c.id); await S.leave(gc, m, null); ok("a game without a save has a moment too", eq(await S.moment(gc), m)); await cart(`/data/saves/mGBA/${c.id}.srm`, bytes(31, 100)); ok("its first save makes that moment old", await S.moment(gc) === null);
{ // the engine takes the save out of its store and puts it back a little later: the place must not count as old, neither read nor written then (Claude 33620)
  const path = `/data/saves/mGBA/${c.id}.srm`, box = f => new Promise((y, n) => { const r = indexedDB.open("/data/saves", 21); r.onerror = n; r.onsuccess = () => { const t = r.result.transaction("FILE_DATA", "readwrite"); f(t.objectStore("FILE_DATA")); t.oncomplete = () => { r.result.close(); y(); }; }; });
  const kept = await cart(path), hole = async ms => { await box(s => s.delete(path)); setTimeout(() => box(s => s.put(kept, path)), ms); }, rest = () => new Promise(r => setTimeout(r, 300));
  await S.leave(gc, m, null); await hole(60); ok("the save is missing for a moment while the place is read: it still counts", eq(await S.moment(gc), m)); await rest();
  await hole(60); await S.leave(gc, m, null); await rest(); ok("and while it is written: it is good afterwards", eq(await S.moment(gc), m));
  await box(s => s.delete(path)); ok("really gone: the place is old, as before", await S.moment(gc) === null); await box(s => s.put(kept, path)); }

// Save a copy, and back in
const copy = new File([await S.copyOut()], "saves.zip"); ok("nothing to do when all is there", await S.copyIn(copy, () => { throw new Error("asked"); }) === 0);
const was = (await cart(`/data/saves/Nestopia/${a.id}.srm`)).contents; await S.removeSave(g); ok("a save deleted: cartridge, state and moment", !await cart(`/data/saves/Nestopia/${a.id}.srm`) && !await st(`${a.id}.nes.state`) && await S.moment(g) === null && !(await st("?EJS_KEYS!")).includes(`${a.id}.nes.state`));
ok("the game is still there", eq(await S.file(a.id), nes.data)); ok("back from the copy", await S.copyIn(copy, () => { throw new Error("asked"); }) === 1 && eq((await cart(`/data/saves/Nestopia/${a.id}.srm`)).contents, was) && eq(await st(`${a.id}.nes.state`), s1));
await cart(`/data/saves/Nestopia/${a.id}.srm`, bytes(37, 8192)); let asked = null; ok("another save is there: asked, and left alone on no", await S.copyIn(copy, l => (asked = l, false)) === 0 && asked.join() === "<b>New</b> name" && eq((await cart(`/data/saves/Nestopia/${a.id}.srm`)).contents, new Int8Array(bytes(37, 8192))), asked);
ok("replaced on yes", await S.copyIn(copy, () => true) === 1 && eq((await cart(`/data/saves/Nestopia/${a.id}.srm`)).contents, was)); ok("after a replaced save the moment is the one that belongs to it", eq(await S.moment(await G(a.id)), m));
{ const m2 = bytes(41, 700); let asked2 = 0; await S.leave(await G(a.id), m2, null); ok("only the place differs: asked, and it stays on no", await S.copyIn(copy, () => { asked2++; return false; }) === 0 && asked2 === 1 && eq(await S.moment(await G(a.id)), m2), asked2);
  await cart(`/data/saves/Nestopia/${a.id}.srm`, bytes(37, 8192)); await S.leave(await G(a.id), m2, null); ok("save and place differ, replaced on yes: both are those of the copy", await S.copyIn(copy, () => true) === 1 && eq((await cart(`/data/saves/Nestopia/${a.id}.srm`)).contents, was) && eq(await S.moment(await G(a.id)), m)); }
{ // 0.13.9 (Gemini, hunt 19 no 4): the copy holds only a save, here lies only a place made without one. Asked first; the save alone would make the place old, and it was gone without a word
  const one = await S.add({ name: "Save in the copy only.nes", data: bytes(51) }), path = `/data/saves/Nestopia/${one.id}.srm`, sv = bytes(53, 8192), p = bytes(59, 700); await cart(path, sv); const old = new File([await S.copyOut()], "old.zip");
  await S.removeSave(await G(one.id)); await S.leave(await G(one.id), p, null); let q = 0; await S.copyIn(old, () => { q++; return false; }); ok("a save from a copy would take the place away: asked", q === 1, q); ok("no: the place still goes on, no save laid beside it", eq(await S.moment(await G(one.id)), p) && !await cart(path));
  await S.copyIn(old, () => true); ok("yes: the save of the copy is there", eq((await cart(path))?.contents, new Int8Array(sv))); q = 0; await S.copyIn(old, () => { q++; return true; }); ok("the same copy again: nothing to ask", q === 0, q); await S.removeSave(await G(one.id)); await S.removeGame(one.id); }
{ // a game with nothing but its place: deleted, copied, brought back where nobody knows it yet, copied again
  const only = { name: "Only a place.gb", data: bytes(43) }, d = await S.add(only), inside = async () => { const u = new Uint8Array(await (await S.copyOut()).arrayBuffer()); return [NizbotOpen.list(u, /./).some(x => x.name === `${d.id}.gb.moment`), new TextDecoder().decode(u).includes("Only a place")]; };
  await S.leave(await G(d.id), bytes(47, 600), null); await S.removeGame(d.id); ok("deleted, only a place: in the copy, with its name", (await inside()).every(Boolean), await inside()); const c2 = new File([await S.copyOut()], "c2.zip");
  await new Promise(r => { const q = indexedDB.open("nizbot-pocket"); q.onsuccess = () => { const t = q.result.transaction("moments", "readwrite"), s = t.objectStore("moments"); s.delete(d.id); s.delete("gone:" + d.id); t.oncomplete = () => { q.result.close(); r(); }; }; });
  ok("really gone", !(await inside())[0]); await S.copyIn(c2, () => false); ok("brought back before the game is there: in the next copy, with its name", (await inside()).every(Boolean), await inside());
  await S.add(only); ok("and the game added later goes on there", eq(await S.moment(await G(d.id)), bytes(47, 600)) && (await G(d.id)).played > 0); }
await S.removeGame(a.id); ok("a game deleted, its save kept", !await S.file(a.id) && !await G(a.id) && !!await cart(`/data/saves/Nestopia/${a.id}.srm`)); ok("added again, the save is its own again", (await S.add(nes)).id === a.id && eq((await cart(`/data/saves/Nestopia/${a.id}.srm`)).contents, was));
const back = await G(a.id); ok("and its place too: Continue", back.played > 0 && eq(await S.moment(back), m));
await S.removeGame(a.id); const all = NizbotOpen.list(new Uint8Array(await (await S.copyOut()).arrayBuffer()), /./).map(x => x.name); ok("a deleted game's save, state and place are in the copy", [".srm", ".nes.state", ".nes.moment"].every(x => all.includes(a.id + x)), all); await S.add(nes); await S.rename(a.id, "<b>New</b> name");

// files that are not what they say
await fails("no zip", () => S.copyIn(new File([bytes(3)], "x.zip"), () => true), /not a copy of saves/); await fails("cut in half", () => S.copyIn(new File([copy.slice(0, copy.size >> 1)], "x.zip"), () => true), /damaged/);
const hurt = new Uint8Array(await copy.arrayBuffer()); hurt[Math.min(9000, hurt.length >> 1)] ^= 255; await fails("one byte turned", () => S.copyIn(new File([hurt], "x.zip"), () => true), /damaged/);
const text = [...new Uint8Array(await copy.arrayBuffer())].map(x => String.fromCharCode(x)).join(""), swap = (x, y) => new File([Uint8Array.from(text.replaceAll(x, y), ch => ch.charCodeAt(0))], "x.zip"); await fails("no list of names in it", () => S.copyIn(swap("names.json", "namez.json"), () => true), /not a copy of saves/);
const count = async () => (await new Promise(r => { const q = indexedDB.open("/data/saves"); q.onsuccess = () => { const k = q.result.transaction("FILE_DATA").objectStore("FILE_DATA").getAllKeys(); k.onsuccess = () => { q.result.close(); r(k.result); }; }; }));
const before = (await count()).length; ok("half a checksum is none", await S.copyIn(swap(`${a.id}.srm`, `../../${a.id.slice(6)}.srm`), () => true) === 0 && (await count()).length === before);
ok("a path in a name: only its last part counts, nothing lies outside", await S.copyIn(swap(`${a.id}.nes.moment`, `../abc/${a.id}.srm`), () => true) === 1 && (await count()).length === before && (await count()).every(k => !k.includes("..") && !k.includes("abc/")), await count());
say(`${n} tried, ${bad} red`); document.title = bad ? "RED" : "GREEN";
