#!/usr/bin/env python3
"""Writes a tiny home-made .sms test cartridge (32 KB). Every byte comes from this file and make_test_rom.py. SPDX-License-Identifier: GPL-3.0-or-later      usage: python3 make_test_sms.py test.sms
The cross moves a square, button 2 beeps and counts in the cartridge save, button 1 inverts the screen. No maker's words in the header.
Memory from C000 as in make_test_rom.py: 'N','Z','B','T', keys now, count, frames, keys ever; C010, C011 the square. right 1, left 2, up 4, down 8, button 2 16, button 1 32."""
import re, sys, pathlib
exec(re.search(r"^FONT = \{.*?\n\s*\"E\".*?\}", pathlib.Path(__file__).with_name("make_test_rom.py").read_text(), re.S | re.M).group())
TILES, TEXT = [" ", "N", "I", "Z", "B", "O", "T", "E", "S"], "NIZBOT TEST"
c, L, F = bytearray(), {}, []
def b(*v): c.extend(v)
def lab(n): L[n] = len(c)
def jr(op, n): b(op, 0); F.append((len(c) - 1, n, 0))      # 20 nz, 28 z, 18 always
def w(op, n): b(op, 0, 0); F.append((len(c) - 2, n, 1))
def out(p, v): b(0x3E, v, 0xD3, p)
def vdp(a, f): out(0xBF, a & 255); out(0xBF, a >> 8 | f)
def lda(a): b(0x3A, a & 255, a >> 8)
def sta(a, v=None):
    if v is not None: b(0x3E, v)
    b(0x32, a & 255, a >> 8)
def copy(n, size):
    w(0x21, n); b(0x01, size & 255, size >> 8); l = f"c{len(c)}"; lab(l); b(0x7E, 0xD3, 0xBE, 0x23, 0x0B, 0x78, 0xB1); jr(0x20, l)
b(0xF3, 0xED, 0x56); w(0xC3, "start"); b(*[0] * (0x38 - len(c))); b(0xED, 0x4D); b(*[0] * (0x66 - len(c))); b(0xED, 0x45)
lab("start"); b(0x31, 0xF0, 0xDF); w(0x21, "regs"); b(0x06, 22, 0x0E, 0xBF, 0xED, 0xB3)
vdp(0, 0x40); b(0x01, 0, 0x40); lab("z"); b(0xAF, 0xD3, 0xBE, 0x0B, 0x78, 0xB1); jr(0x20, "z")
vdp(0, 0xC0); copy("pal", 32); vdp(0, 0x40); copy("tiles", 320); vdp(0x3800 + (8 * 32 + 10) * 2, 0x40); copy("text", 22)
for v in (0x9F, 0xBF, 0xDF, 0xFF): out(0x7F, v)
for i, v in enumerate(b"NZBT" + bytes(4)): sta(0xC000 + i, v)
sta(0xC010, 120); sta(0xC011, 100); sta(0xFFFC, 8)                       # cartridge save memory at 8000
lda(0x8001); b(0xFE, 0x5A); jr(0x28, "saved"); sta(0x8000, 0); sta(0x8001, 0x5A); lab("saved")
out(0xBF, 0xC0); out(0xBF, 0x81)                                         # screen on
lab("loop"); lab("wait"); b(0xDB, 0xBF, 0xE6, 0x80); jr(0x28, "wait")
lda(0xC006); b(0x3C); sta(0xC006); b(0xDB, 0xDC, 0x2F, 0x47, 0x0E, 0)
for bit, to in ((3, 0), (2, 1), (0, 2), (1, 3), (5, 4), (4, 5)): b(0xCB, 0x40 + 8 * bit, 0x28, 2, 0xCB, 0xC1 + 8 * to)
lda(0xC004); b(0x57, 0x79); sta(0xC004); lda(0xC007); b(0xB1); sta(0xC007)
b(0x7A, 0x2F, 0xA1, 0xE6, 16); jr(0x28, "noA"); lda(0x8000); b(0x3C); sta(0x8000)
for v in (0x8E, 0x0F, 0x90): out(0x7F, v)
lab("noA"); b(0xCB, 0x61); jr(0x20, "on"); out(0x7F, 0x9F); lab("on"); lda(0x8000); sta(0xC005)
b(0x21, 0x10, 0xC0)
for bit, op in ((0, 0x34), (1, 0x35)): b(0xCB, 0x41 + 8 * bit, 0x28, 1, op)
b(0x23)
for bit, op in ((2, 0x35), (3, 0x34)): b(0xCB, 0x41 + 8 * bit, 0x28, 1, op)
vdp(0x3F00, 0x40); lda(0xC011); b(0xD3, 0xBE); out(0xBE, 0xD0); vdp(0x3F80, 0x40); lda(0xC010); b(0xD3, 0xBE); out(0xBE, 9)
vdp(0, 0xC0); b(0x3E, 0, 0x16, 0x3F, 0xCB, 0x69); jr(0x28, "p"); b(0x3E, 0x3F, 0x16, 0); lab("p"); b(0xD3, 0xBE, 0x7A, 0xD3, 0xBE); w(0xC3, "loop")
lab("regs"); b(0x04, 0x80, 0x80, 0x81, 0xFF, 0x82, 0xFF, 0x83, 0xFF, 0x84, 0xFF, 0x85, 0xFB, 0x86, 0, 0x87, 0, 0x88, 0, 0x89, 0xFF, 0x8A)
lab("pal"); b(0, 0x3F, *[0] * 14, 0, 0x3F, *[0] * 14)
lab("tiles")
for ch in TILES:
    for r in FONT[ch]: b(r, 0, 0, 0)
b(*[0xFF, 0, 0, 0] * 8)
lab("text"); [b(TILES.index(x), 0) for x in TEXT]
for at, n, k in F:
    if k: c[at], c[at + 1] = L[n] & 255, L[n] >> 8
    else: d = L[n] - at - 1; assert -128 <= d < 128, n; c[at] = d & 255
open(sys.argv[1], "wb").write(bytes(c) + bytes(0x8000 - len(c))); print(sys.argv[1], "code", len(c))
