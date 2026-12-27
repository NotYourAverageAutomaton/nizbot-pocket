#!/usr/bin/env python3
"""Writes a tiny home-made .md test cartridge (64 KB). Every byte comes from this file and make_test_rom.py. SPDX-License-Identifier: GPL-3.0-or-later      usage: python3 make_test_md.py test.md
The cross moves a square, C beeps and counts in the cartridge save, B inverts the screen, A and START count as keys. No maker's words in the header.
Memory from FF0000 as in make_test_rom.py: 'N','Z','B','T', keys now, count, frames, keys ever; +10, +11 the square. right 1, left 2, up 4, down 8, C 16, B 32, A 64, START 128."""
import re, sys, pathlib
exec(re.search(r"^FONT = \{.*?\n\s*\"E\".*?\}", pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else pathlib.Path(__file__).with_name("make_test_rom.py")).read_text(), re.S | re.M).group())
TILES, TEXT, ORG = [" ", "N", "I", "Z", "B", "O", "T", "E", "S"], "NIZBOT TEST", 0x200
c, L, F = bytearray(), {}, []
def w(*v):
    for x in v: c.extend(x.to_bytes(2, "big"))
def lab(n): L[n] = ORG + len(c)
def br(op, n): w(op, 0); F.append((len(c) - 2, n, "r"))                 # word branch: 6000 always, 6600 ne, 6700 eq; dbf 51C8
def lea(op, n): w(op, 0, 0); F.append((len(c) - 4, n, "a"))
def vdp(v): w(0x20BC, v >> 16, v & 0xFFFF)
def out(a, v): w(0x13FC, v, a >> 16, a & 0xFFFF)
def bit(op, n, d): w(op | d, n)
PSG = 0xC00011
w(0x46FC, 0x2700, 0x41F9, 0xC0, 4, 0x43F9, 0xC0, 0, 0x45F9, 0xFF, 0, 0x47F9, 0xA1, 3, 0x4BF9, 0x20, 1)
for r in (0x8004, 0x8114, 0x8230, 0x8407, 0x8578, 0x8700, 0x8B00, 0x8C81, 0x8D3F, 0x8F02, 0x9001, 0x9100, 0x9200): w(0x30BC, r)
vdp(0x40000000); w(0x303C, 0x7FFF); lab("z"); w(0x32BC, 0); br(0x51C8, "z")
vdp(0x40000000); lea(0x49F9, "tiles"); w(0x303C, 159); lab("t"); w(0x329C); br(0x51C8, "t")
vdp(0x441C0003)
for ch in TEXT: w(0x32BC, TILES.index(ch))
out(0xA130F1, 1); out(0xA10009, 0x40)
for v in (0x9F, 0xBF, 0xDF, 0xFF): out(PSG, v)
w(0x24BC, 0x4E5A, 0x4254, 0x42AA, 4, 0x357C, 0x7864, 0x10, 0x0C2D, 0x5A, 2); br(0x6700, "saved"); w(0x1ABC, 0, 0x1B7C, 0x5A, 2); lab("saved")
w(0x30BC, 0x8154)
lab("loop"); lab("w1"); w(0x3010, 0x0800, 3); br(0x6600, "w1"); lab("w2"); w(0x3010, 0x0800, 3); br(0x6700, "w2")
w(0x522A, 6, 0x16BC, 0x40, 0x4E71, 0x4E71, 0x1013, 0x16BC, 0, 0x4E71, 0x4E71, 0x1213, 0x4600, 0x4601, 0x7400)
for d, n, v in ((0, 3, 1), (0, 2, 2), (0, 0, 4), (0, 1, 8), (0, 5, 16), (0, 4, 32), (1, 4, 64), (1, 5, 128)): bit(0x0800, n, d); w(0x6704, 0x0002, v)
w(0x162A, 4, 0x1542, 4, 0x852A, 7, 0x4603, 0xC602); bit(0x0800, 4, 3); br(0x6700, "noA"); w(0x5215)
for v in (0x8E, 0x0F, 0x90): out(PSG, v)
lab("noA"); bit(0x0800, 4, 2); br(0x6600, "on"); out(PSG, 0x9F); lab("on"); w(0x1555, 5)
for n, op, at in ((0, 0x522A, 0x10), (1, 0x532A, 0x10), (2, 0x532A, 0x11), (3, 0x522A, 0x11)): bit(0x0800, n, 2); w(0x6704, op, at)
vdp(0x70000003)
for at, rest in ((0x11, (0x32BC, 0, 0x32BC, 9)), (0x10, ())): w(0x7000, 0x102A, at, 0x0640, 128, 0x3280, *rest)
w(0x303C, 0, 0x323C, 0x0EEE); bit(0x0800, 5, 2); w(0x6702, 0xC141); vdp(0xC0000000); w(0x3280, 0x3281); br(0x6000, "loop")
lab("rte"); w(0x4E73)
lab("tiles")
for ch in TILES:
    for r in FONT[ch]: c.extend(sum((r >> (7 - i) & 1) << 4 * (7 - i) for i in range(8)).to_bytes(4, "big"))
c.extend(b"\x11" * 32)
for at, n, k in F:
    if k == "r": d = L[n] - ORG - at; c[at:at + 2] = (d & 0xFFFF).to_bytes(2, "big")
    else: c[at:at + 4] = L[n].to_bytes(4, "big")
rom = bytearray(0x10000); rom[0:8] = (0x00FFFE00).to_bytes(4, "big") + ORG.to_bytes(4, "big")
for i in range(2, 64): rom[4 * i:4 * i + 4] = L["rte"].to_bytes(4, "big")
rom[0x120:0x12B] = TEXT.encode(); rom[0x1A0:0x1A8] = bytes(4) + (0xFFFF).to_bytes(4, "big"); rom[0x1B0:0x1BC] = b"RA\xF8\x20" + (0x200001).to_bytes(4, "big") + (0x203FFF).to_bytes(4, "big"); rom[0x1F0:0x1F3] = b"JUE"
rom[ORG:ORG + len(c)] = c; open(sys.argv[1], "wb").write(rom); print(sys.argv[1], "code", len(c))
