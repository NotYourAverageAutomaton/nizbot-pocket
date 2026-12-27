#!/usr/bin/env python3
"""Writes a tiny home-made .nes test cartridge (40 KB) for the touch layer. Every byte comes from this file.
SPDX-License-Identifier: GPL-3.0-or-later      usage: python3 make_test_nes.py test.nes [edge]
With "edge" the whole picture is white and the outer left column switched off, as many games do: a black strip shows if it is not cut.
It is not a game: the cross moves a square, A beeps and counts in the cartridge save, B inverts the screen.
For automatic tests, memory from 0300 reads as in make_test_rom.py: 'N','Z','B','T', keys held now, A count, frame counter,
bits held at any time since power on; 0310 and 0311 are the square. Key bits: right 1, left 2, up 4, down 8, A 16, B 32,
select 64, start 128."""
import pathlib, re, sys
EDGE = "edge" in sys.argv[2:]
font = re.search(r"^FONT = \{.*?\n\s*\"E\".*?\}", pathlib.Path(__file__).with_name("make_test_rom.py").read_text(), re.S | re.M).group()
exec(font)                                                             # the same letters as the other cartridge
TILES, TEXT = [" ", "N", "I", "Z", "B", "O", "T", "E", "S"], "NIZBOT TEST"

ORG, code, labels, fixes = 0xC000, bytearray(), {}, []
def b(*v): code.extend(v)
def label(n): labels[n] = ORG + len(code)
def br(op, n): b(op, 0); fixes.append((len(code) - 1, n, "r"))        # D0 not zero, F0 zero, 10 plus, 90 no carry
def ab(op, n): b(op, 0, 0); fixes.append((len(code) - 2, n, "a"))
def lda(v): b(0xA9, v)
def ld(a): b(0xAD, a & 255, a >> 8)
def st(a, v=None):
    if v is not None: lda(v)
    b(0x8D, a & 255, a >> 8)
def mapper(a, v):                                                      # five single bits, lowest first
    for i in range(5): st(a, v >> i & 1)

label("start"); b(0x78, 0xD8, 0xA2, 0xFF, 0x9A)                        # sei, cld, stack
st(0x2000, 0); st(0x2001, 0); st(0x4017, 0x40); st(0x4010, 0)
for n in ("v1", "v2"): label(n); b(0x2C, 0x02, 0x20); br(0x10, n)      # two pictures until the video part is awake
st(0x8000, 0x80); mapper(0x8000, 0x0F); mapper(0xE000, 0)              # 16 K banks, last one fixed; save memory on
lda(0); b(0xA2, 0)
label("clr"); b(0x95, 0, 0x9D, 0, 3, 0xE8); br(0xD0, "clr")            # clear 0000 and 0300
lda(0xFF); label("oam"); b(0x9D, 0, 2, 0xE8); br(0xD0, "oam")          # all sprites off the screen
for i, v in enumerate(b"NZBT"): st(0x300 + i, v)
st(0x310, 120); st(0x311, 120)
ld(0x6001); b(0xC9, 0x5A); br(0xF0, "saved")                           # first power on: count = 0
st(0x6000, 0); st(0x6001, 0x5A)
label("saved")
st(0x2006, 0x20); st(0x2006, 0); lda(9 if EDGE else 0); b(0xA0, 4, 0xA2, 0)           # empty background, 1 KB
label("bg"); b(0x8D, 7, 0x20, 0xE8); br(0xD0, "bg"); b(0x88); br(0xD0, "bg")
if EDGE:                                                               # one color for the whole picture
    st(0x2006, 0x23); st(0x2006, 0xC0); lda(0); b(0xA2, 64); label("one"); b(0x8D, 7, 0x20, 0xCA); br(0xD0, "one")
st(0x2006, 0x21); st(0x2006, 0x2A); b(0xA2, 0)                         # the words
label("tx"); ab(0xBD, "text"); st(0x2007); b(0xE8, 0xE0, len(TEXT)); br(0xD0, "tx")
st(0x4015, 1); st(0x2000, 0x80)
label("wait"); ab(0x4C, "wait")                                        # everything else happens once per picture

label("nmi")
lda(0); st(0x2003); st(0x4014, 2)                                      # sprites
b(0xEE, 6, 3)                                                          # frame counter
ld(0x304); b(0x85, 0x10)                                               # keys of the last picture
st(0x4016, 1); st(0x4016, 0); st(0x304, 0); b(0xA2, 0)
label("key"); ld(0x4016); b(0x29, 1); br(0xF0, "up")                   # eight keys, one after the other
ld(0x304); ab(0x1D, "bits"); st(0x304)
label("up"); b(0xE8, 0xE0, 8); br(0xD0, "key")
ld(0x304); b(0x0D, 7, 3); st(0x307)                                    # ever held
b(0xA5, 0x10, 0x49, 0xFF, 0x2D, 4, 3, 0x29, 0x10); br(0xF0, "noA")     # A newly pressed: count and beep
b(0xEE, 0, 0x60); st(0x4000, 0x84); st(0x4001, 8); st(0x4002, 0xFD); st(0x4003, 8)
label("noA"); ld(0x6000); st(0x305)
for bit, op, at in ((1, 0xEE, 0x10), (2, 0xCE, 0x10), (4, 0xCE, 0x11), (8, 0xEE, 0x11)):    # move the square
    ld(0x304); b(0x29, bit); br(0xF0, f"m{bit}"); b(op, at, 3); label(f"m{bit}")
ld(0x311); st(0x200); st(0x201, 9); st(0x202, 0); ld(0x310); st(0x203)
b(0xA2, 0x0F, 0xA0, 0x30); ld(0x304); b(0x29, 0x20); br(0xF0, "pal"); b(0xA2, 0x30, 0xA0, 0x0F)       # B held: black and white swap
label("pal"); st(0x2006, 0x3F); st(0x2006, 0); b(0x8E, 7, 0x20); b(*[0x8C, 7, 0x20] * 3)
st(0x2006, 0x3F); st(0x2006, 0x10); b(0x8E, 7, 0x20); b(*[0x8C, 7, 0x20] * 3)
lda(0); st(0x2005); st(0x2005); st(0x2000, 0x80); st(0x2001, 0x1C if EDGE else 0x1E)
label("irq"); b(0x40)
label("bits"); b(16, 32, 64, 128, 4, 8, 2, 1)
label("text"); b(*[TILES.index(c) for c in TEXT])

for at, name, kind in fixes:
    t = labels[name]
    if kind == "r": d = t - (ORG + at + 1); assert -128 <= d < 128; code[at] = d & 255
    else: code[at], code[at + 1] = t & 255, t >> 8
bank = code + bytes(0x4000 - len(code)); bank[0x3FFA:] = b"".join(labels[n].to_bytes(2, "little") for n in ("nmi", "start", "irq"))
chars = b"".join(bytes(FONT[c]) + bytes(8) for c in TILES) + b"\xff" * 8 + bytes(8)
rom = b"NES\x1a" + bytes([2, 1, 0x12]) + bytes(9) + bytes(0x4000) + bank + chars + bytes(0x2000 - len(chars))
open(sys.argv[1], "wb").write(rom)
print(sys.argv[1], len(rom), "bytes, code", len(code))
