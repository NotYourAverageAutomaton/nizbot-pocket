/* SPDX-License-Identifier: GPL-3.0-or-later. nizbot-replay.js on a made-up engine. It looks at the keys once a picture, as the real ones do (measured), and what it saw must be what the list says.
   Open test_replay.html: the page title says the result. */
(async () => {
  const out = []; let bad = 0; const ok = (what, v, d = "") => { if (!v) bad++; out.push(`${v ? "ok  " : "BAD "} ${what} ${v ? "" : JSON.stringify(d)}`); };
  const c = document.createElement("canvas"); c.width = 160; c.height = 144; c.getContext("2d").fillRect(0, 0, 9, 9); const png = new Uint8Array(await (await new Promise(r => c.toBlob(r))).arrayBuffer());
  const NAME = { 0: "B", 2: "SELECT", 3: "START", 4: "UP", 5: "DOWN", 6: "LEFT", 7: "RIGHT", 8: "A" }, B = 0, LEFT = 6, RIGHT = 7, A = 8, plain = l => l.filter((x, i) => x.split(" ")[1] !== (i ? l[i - 1].split(" ")[1] : "-"));
  // steps: for every picture the keys that go down (8) or up (-8, B up is "-0") while it is shown
  const run = async steps => {
    let n = 0; const held = new Set(), saw = [], got = []; const m = { getFrameNum: () => n, screenshot: async () => png, simulateInput: (p, k, v) => { got.push([k, v]); if (p === 0 && NAME[k]) v ? held.add(NAME[k]) : held.delete(NAME[k]); } };
    const r = NizbotReplay.start({ gameManager: m, paused: false }, "g", "0".repeat(64), null); let was = "-"; for (n = 100; n < 100 + steps.length; n++) { for (const s of steps[n - 100]) m.simulateInput(0, Math.abs(+s), Object.is(s, "-0") || s < 0 ? 0 : 1); const now = [...held].sort().join("+") || "-"; if (now !== was) saw.push(`${n} ${now}`); was = now; }
    n += 9; await r.end("player"); const text = NizbotReplay.kept().text, list = text.split("\n").slice(text.split("\n").findIndex(x => x.startsWith("changes ")) + 1, -2); return { text, list, saw, got, same: plain(list).join() === saw.join(), once: list.every((x, i) => !i || +x.split(" ")[0] > +list[i - 1].split(" ")[0]) };
  };
  const row = async (what, steps, extra = () => true) => { const r = await run(steps); ok(what, r.same && r.once && extra(r), { list: r.list, saw: r.saw }); return r; };
  const r = await row("one key, some pictures long", [[A], [], [], [-A]], r => r.list.join() === "100 A,103 -"); ok("the form is the old one", /^NIZBOT-KEYS 1\ngame 0{64}\nengine \S+ \S+ pocket-0\.0\.0\nbegan switch-on\nsave none\nended player\npictures 114\nsum 114 [0-9a-f]{64}\nchanges 2\n100 A\n103 -\nEND\n$/.test(r.text), r.text);
  await row("two keys let go within one picture", [[RIGHT], [A], [], [-A, -RIGHT], [], []], r => r.list.at(-1) === "103 -"); await row("three", [[RIGHT, A, B], [], [-A, -RIGHT, "-0"], []], r => r.list.at(-1) === "102 -"); await row("two pressed within one", [[RIGHT, A], [], [-RIGHT], [-A]]);
  await row("one let go and another pressed", [[LEFT], [], [-LEFT, RIGHT], [], [-RIGHT]]); await row("the other way round", [[LEFT], [], [RIGHT, -LEFT], [], [-RIGHT]]);
  await row("a quick tap: the engine never sees it, the list neither", [[], [A, -A], [], []], r => !r.saw.length); await row("a quick tap while another key is held", [[RIGHT], [], [A, -A], [], [-RIGHT]]); await row("let go and pressed again at once", [[A], [], [-A, A], [], [-A]]); await row("a tap beginning in the very picture another one ends", [[A], [-A, B], ["-0", A], [-A]]);
  await row("double release, and the next picture a press", [[RIGHT, A], [-A, -RIGHT], [A], [-A], [RIGHT]]);
  { let z = 7; const rnd = k => ((z = Math.imul(z, 1103515245) + 12345 & 0x7fffffff) >> 12) % k, on = new Set(), steps = []; for (let i = 0; i < 3000; i++) { const s = []; for (let j = rnd(4); j--;) { const k = [B, 4, 5, LEFT, RIGHT, A][rnd(6)]; if (on.delete(k)) s.push(k ? -k : "-0"); else { on.add(k); s.push(k); } } steps.push(s); } const r = await row("three thousand pictures of anything", steps, r => r.saw.length > 1000); ok("and every key goes on to the engine, untouched", r.got.length === steps.flat().length); }
  localStorage.removeItem("nizbot-run"); document.body.textContent = out.join("\n"); document.title = bad ? `${bad} BAD of ${out.length}` : `all ${out.length} ok`;
})().catch(x => { document.body.textContent = String(x.stack || x); document.title = "threw"; });
