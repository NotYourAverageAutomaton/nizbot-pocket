/* SPDX-License-Identifier: GPL-3.0-or-later. Open test_words.html: the page title says the result. */
const W = NizbotWords, out = []; let bad = 0;
const eq = (what, got, want) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) bad++; out.push(`${ok ? "ok  " : "BAD "} ${what}${ok ? "" : `: got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`}`); };
for (const [a, b] of [["Moon Garden.gba", "Moon Garden"], ["Moon_Garden (Europe) (Rev 1) [!].GBA", "Moon Garden"], ["Garden, The - Night (USA).gb", "The Garden - Night"], ["Owl, An.nes", "An Owl"], ["Salt, Pepper.gbc", "Salt, Pepper"], ["Dr. Owl.nes", "Dr. Owl"], ["(Prototype).sms", "(Prototype)"], [".gba", "Game"], ["", "Game"], ["Ike's best (old one)", "Ike's best (old one)"], ["Mr. Night", "Mr. Night"], ["  my_game  ", "my_game"], ["<img src=x onerror=alert(1)>.gb", "<img src=x onerror=alert>"], ["月の庭 (Japan).gba", "月の庭"]]) eq(`title ${a}`, W.title(a), b);
const g = (id, name, played = 0, added = 1) => ({ id, name, ext: name.split(".").pop().toLowerCase(), played, added });
eq("two of one title", [...W.titles([g("a", "Moon (USA).gba"), g("b", "moon (Europe).gba"), g("c", "Sun (USA).gba")]).values()], ["Moon (USA)", "moon (Europe)", "Sun"]);
eq("one title, two kinds", [...W.titles([g("a", "Moon.gba"), g("b", "Moon.nes")]).values()], ["Moon .gba", "Moon .nes"]);
const D = (...a) => new Date(...a).getTime(), now = D(2026, 11, 27, 9, 0);              // a Sunday
for (const [what, at, want] of [["never", 0, "Not played yet"], ["this morning", D(2026, 11, 27, 0, 5), "Played today"], ["a clock that runs ahead", D(2026, 11, 28, 8), "Played today"], ["yesterday 21:00", D(2026, 11, 26, 21), "Played last night"], ["yesterday 15:00", D(2026, 11, 26, 15), "Played yesterday"], ["Friday late", D(2026, 11, 25, 23, 59), "Played on Friday"], ["six days", D(2026, 11, 21, 1), "Played on Monday"], ["seven days", D(2026, 11, 20, 23), "Played on December 20"], ["last year", D(2025, 2, 3), "Played on March 3, 2025"]]) eq(what, W.played(at, now), want);
eq("across the change of clocks", W.played(D(2026, 2, 28, 23, 30), D(2026, 2, 29, 23, 0)), "Played last night"); eq("and the American one, 23 hours", W.played(D(2026, 2, 7, 23, 30), D(2026, 2, 8, 23, 0)), "Played last night"); eq("across a new year", W.played(D(2026, 11, 31, 22), D(2027, 0, 1, 8)), "Played last night");
eq("other games, other colors", [W.hue("000001"), W.hue("0000ff"), W.hue("00ff00")], [1, 255, 120]);
eq("color stays, and is one", [W.hue("ffffff00"), W.hue("ffffff99"), W.hue("000000"), W.hue("zz")], [W.hue("ffffff"), W.hue("ffffff"), 0, 0]);
const ids = r => ({ now: r.now && r.now.id, rows: r.rows.map(x => [x.name, x.games.map(y => y.id).join("")]) });
eq("nothing there", ids(W.shelves([])), { now: null, rows: [] });
eq("few games: one row", ids(W.shelves([g("a", "a.gba", 5), g("b", "b.nes")])), { now: "a", rows: [["Your games", "ab"]] });
eq("many of one kind: one row", ids(W.shelves([..."abcdefgh"].map(x => g(x, x + ".gb")))), { now: null, rows: [["Your games", "abcdefgh"]] });
eq("many: new ones first, then by ending", ids(W.shelves([g("a", "a.gba", 9), g("b", "b.nes", 8), g("c", "c.gb", 0, 3), g("d", "d.gbc", 0, 7), g("e", "e.sms", 7), g("f", "f.gba", 6), g("h", "h.gba", 5)])), { now: "a", rows: [["Just added", "dc"], [".gba", "afh"], [".gb and .gbc", "cd"], [".nes", "b"], [".sms", "e"]] });
document.body.textContent = out.join("\n"); document.title = bad ? `${bad} BAD of ${out.length}` : `all ${out.length} ok`;
