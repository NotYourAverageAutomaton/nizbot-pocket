/* The zip reader against good files and against files made to hurt it. SPDX-License-Identifier: GPL-3.0-or-later
   Start  python3 -m http.server 8000 --bind 127.0.0.1  in this repository, then open http://localhost:8000/test/test_open.html */
const z = b => { let c = -1; for (const x of b) { c ^= x; for (let i = 0; i < 8; i++) c = c >>> 1 ^ (c & 1 ? 0xEDB88320 : 0); } return ~c >>> 0; };
const deflate = async b => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new CompressionStream("deflate-raw"))).arrayBuffer());
const lines = [], say = (...a) => { lines.push(a.join(" ")); document.body.textContent = lines.join("\n"); };
const GBA = new Uint8Array(65536); GBA[3] = 0xEA; GBA[0xB2] = 0x96;
const enc = new TextEncoder(), u16 = n => [n & 255, n >> 8 & 255], u32 = n => [...u16(n), ...u16(n >>> 16)], bytes = (...p) => Uint8Array.from(p.flatMap(x => [...x]));
const GB = new Uint8Array(32768).map((_, i) => i * 7), NES = new Uint8Array(16 + 40960).map((_, i) => i * 5); NES.set([0x4E, 0x45, 0x53, 0x1A]);
async function zip(files, o = {}) {
  let body = [], dir = [], at = 0;
  for (const [name, data, f = {}] of files) {
    const n = enc.encode(name), m = f.method ?? 8, p = f.raw ?? (m === 8 ? await deflate(data) : data);
    const mid = [...u16(f.flags ?? 0), ...u16(m), 0, 0, 0, 0, ...u32(f.crc ?? z(data)), ...u32(f.packed ?? p.length), ...u32(f.size ?? data.length), ...u16(n.length)];
    const local = bytes([0x50, 0x4B, 3, 4, 20, 0], mid, [f.extra ?? 0, 0], n, new Uint8Array(f.extra ?? 0), p);
    dir.push(bytes([0x50, 0x4B, 1, 2, 20, 0, 20, 0], mid, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], u32(f.from ?? at), n)); body.push(local); at += local.length;
  }
  const d = bytes(...dir), c = o.count ?? files.length;
  return bytes(...body, d, [0x50, 0x4B, 5, 6, 0, 0, 0, 0], u16(c), u16(c), u32(o.dirSize ?? d.length), u32(o.dirAt ?? at), u16((o.note ?? "").length), enc.encode(o.note ?? ""));
}
let bad = 0, n = 0;
const same = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
async function t(what, name, data, want, pick = () => { throw new Error("asked"); }) {
  let got; const t0 = performance.now();
  try { const g = await NizbotOpen(new File([data], name), pick); got = g && [g.name, g.system, g.data]; } catch (x) { got = x.plain ? x.message : "NOT PLAIN: " + x; }
  const ok = want === null ? got === null : want instanceof RegExp ? typeof got === "string" && want.test(got) : Array.isArray(got) && got[0] === want[0] && got[1] === want[1] && same(got[2], want[2]);
  const ms = performance.now() - t0; n++; if (!ok || ms > 3000) { bad++; say("RED", what, "|", Array.isArray(got) ? got.slice(0, 2) : got, Math.round(ms) + " ms"); }
}
const nes = ["a.nes", "nes", NES], gb = ["a.gb", "gb", GB];
await t("plain gb", "a.gb", GB, gb); await t("plain nes", "a.nes", NES, nes); await t("capital", "A.GBC", GB, ["A.GBC", "gb", GB]);
await t("plain gba", "a.gba", GBA, ["a.gba", "gba", GBA]); await t("gba without its mark", "a.gba", new Uint8Array(65536), /damaged or not a game/); await t("zip gba", "x.zip", await zip([["a.gba", GBA]]), ["a.gba", "gba", GBA]);
await t("plain sms", "a.sms", GB, ["a.sms", "sms", GB]); await t("sms too small", "a.sms", new Uint8Array(4000), /damaged or not a game/); await t("zip sms", "x.zip", await zip([["d/a.sms", GB]]), ["a.sms", "sms", GB]);
await t("zip nes", "x.zip", await zip([["a.nes", NES]]), nes); await t("zip gb stored", "x.zip", await zip([["a.gb", GB, { method: 0 }]]), gb);
await t("folder, read me, Mac shadow", "x.zip", await zip([["d/", new Uint8Array()], ["d/read.txt", enc.encode("hi")], ["__MACOSX/d/a.nes", GB], ["d/a.nes", NES]]), nes);
await t("zip note at the end", "x.zip", await zip([["a.nes", NES]], { note: "hello PK\x05\x06 there, this is a longer note" }), nes);
await t("sizes only in the list (streamed zip)", "x.zip", await (async () => { const q = await zip([["a.nes", NES, { flags: 8 }]]); q.fill(0, 14, 26); return q; })(), nes);
await t("extra field", "x.zip", await zip([["a.nes", NES, { extra: 28 }]]), nes);
await t("zip with another name", "x.gb", await zip([["a.nes", NES]]), nes);
await t("two, second picked", "x.zip", await zip([["b.gb", GB], ["a.nes", NES]]), nes, l => (l.join() === "b.gb,a.nes" ? 1 : 9));
await t("two, none picked", "x.zip", await zip([["b.gb", GB], ["a.nes", NES]]), null, () => -1);
await t("path out of the folder", "x.zip", await zip([["../../etc/a.nes", NES]]), nes); await t("path, Windows", "x.zip", await zip([["C:\\x\\a.nes", NES]]), nes);
await t("name with turning and control signs", "x.zip", await zip([["\u202ea\u0000\u0007\u2066.nes", NES]]), nes);
await t("name with html stays text", "x.zip", await zip([["<img src=x onerror=1>.nes", NES]]), ["<img src=x onerror=1>.nes", "nes", NES]);
await t("no game", "x.zip", await zip([["a.txt", GB]]), /no \.gb/); await t("empty zip", "x.zip", await zip([]), /no \.gb/); await t("other file", "a.txt", GB, /Please choose/);
await t("empty file", "a.gb", new Uint8Array(), /too small/); await t("nes without its mark", "a.nes", GB, /damaged or not a game/);
await t("zip in a zip", "x.zip", await zip([["a.gb", await zip([["b.gb", GB]])]]), /another packed/); await t("7z called gb", "a.gb", bytes([0x37, 0x7A, 0xBC, 0xAF, 0x27, 0x1C], GB), /another packed/); await t("rar called gb in a zip", "x.zip", await zip([["a.gb", bytes([0x52, 0x61, 0x72, 0x21, 0x1A, 7, 0], GB)]]), /another packed/);
await t("password", "x.zip", await zip([["a.nes", NES, { flags: 1 }]]), /password/); await t("other packing", "x.zip", await zip([["a.nes", NES, { method: 14 }]]), /cannot read/);
await t("wrong check number", "x.zip", await zip([["a.nes", NES, { crc: 5 }]]), /has changed/);
const bomb = await deflate(new Uint8Array(200 << 20));
await t("bomb that says so", "x.zip", await zip([["a.nes", NES, { raw: bomb, size: 200 << 20 }]]), /too large/); await t("bomb that lies", "x.zip", await zip([["a.nes", NES, { raw: bomb, size: 41000 }]]), /larger than it says/);
await t("bomb, stored, 4 GB", "x.zip", await zip([["a.nes", NES, { method: 0, size: 0xFFFFFFFF, packed: 0xFFFFFFFF }]]), /too large/);
await t("says more than there is", "x.zip", await zip([["a.nes", NES, { size: 60000 }]]), /cut short/); await t("stored, sizes differ", "x.zip", await zip([["a.nes", NES, { method: 0, size: 60000 }]]), /damaged/);
await t("packed part reaches past the list", "x.zip", await zip([["a.nes", NES, { packed: 9999999 }]]), /damaged/); await t("start behind the end", "x.zip", await zip([["a.nes", NES, { from: 0xFFFFFFF0 }]]), /damaged/); await t("start inside another", "x.zip", await zip([["a.nes", NES, { from: 7 }]]), /damaged/);
await t("list behind the end", "x.zip", await zip([["a.nes", NES]], { dirAt: 0xFFFFFF00 }), /damaged/); await t("list too long", "x.zip", await zip([["a.nes", NES]], { dirSize: 0xFFFFFFF }), /damaged/);
await t("65000 promised, one there", "x.zip", await zip([["a.nes", NES]], { count: 65000 }), /too many/); await t("1999 promised, one there", "x.zip", await zip([["a.nes", NES]], { count: 1999 }), /damaged/);
await t("not deflate at all", "x.zip", await zip([["a.nes", NES, { raw: new Uint8Array(500).fill(255) }]]), /cannot be unpacked/);
const good = await zip([["d/b.gb", GB, { method: 0 }], ["a.nes", NES]]);
for (const cut of [4, 21, 30, 1000, good.length - 23, good.length - 1]) await t("cut at " + cut, "x.zip", good.subarray(0, cut), /damaged/);
await t("too big a zip", "x.zip", bytes([0x50, 0x4B, 3, 4], []).length && new Blob([await zip([["a.nes", NES]]), new Uint8Array(65 << 20)]), /too large/); await t("too big a game", "a.gb", new Uint8Array(33 << 20), /too large/);
// 3000 zips with random bytes turned: either the true game or a plain sentence, never another error, never wrong bytes
let r = 7; const rnd = k => (r = Math.imul(r ^ r >>> 15, 2246822519) + 0x9E3779B9 | 0, (r >>> 0) % k);
const small = await zip([["a.nes", NES.slice(0, 9000)]]), truth = NES.slice(0, 9000), spots = [...Array(42).keys(), ...Array(80).keys()].map((x, i) => i < 42 ? x : small.length - 80 + x);
for (let i = 0; i < 3000; i++) {
  const q = small.slice(); for (let j = 0; j <= rnd(3); j++) q[rnd(2) ? spots[rnd(spots.length)] : rnd(q.length)] = rnd(256);
  try { const g = await NizbotOpen(new File([q], "x.zip"), () => 0); n++; if (!same(g.data, truth)) { bad++; say("RED random", i, "wrong bytes"); } }
  catch (x) { n++; if (!x.plain) { bad++; say("RED random", i, String(x)); } }
}
say(`${n} tried, ${bad} red`); document.title = bad ? "RED" : "GREEN";
