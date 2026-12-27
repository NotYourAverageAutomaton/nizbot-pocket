#!/usr/bin/env python3
"""Writes a tiny home-made test cartridge (32 KB) for the touch layer. Every byte comes from this file.
usage: python3 make_test_rom.py test.gb
It is not a game: the cross moves a square, A beeps and counts in the cartridge save, B inverts the screen.
The 48 header bytes where a console maker's logo would sit are left zero on purpose. mGBA knows the cartridge by the open
GBX label at the end of the file instead (64 bytes: the mapper, the sizes, and the word GBX!).
For automatic tests, memory from C000 reads: 'N','Z','B','T', keys held now, A count, frame counter,
bits held at any time since power on. Key bits: right 1, left 2, up 4, down 8, A 16, B 32, select 64, start 128."""
import sys

FONT = {" ": [0] * 8,
        "N": [0x66, 0x76, 0x7E, 0x7E, 0x6E, 0x66, 0x66, 0], "I": [0x3C, 0x18, 0x18, 0x18, 0x18, 0x18, 0x3C, 0],
        "Z": [0x7E, 0x06, 0x0C, 0x18, 0x30, 0x60, 0x7E, 0], "B": [0x7C, 0x66, 0x66, 0x7C, 0x66, 0x66, 0x7C, 0],
        "O": [0x3C, 0x66, 0x66, 0x66, 0x66, 0x66, 0x3C, 0], "T": [0x7E, 0x18, 0x18, 0x18, 0x18, 0x18, 0x18, 0],
        "E": [0x7E, 0x60, 0x60, 0x7C, 0x60, 0x60, 0x7E, 0], "S": [0x3C, 0x66, 0x60, 0x3C, 0x06, 0x66, 0x3C, 0]}
TILES = [" ", "N", "I", "Z", "B", "O", "T", "E", "S"]

code, labels, fixes = bytearray(), {}, []
ORG = 0x150
def b(*v): code.extend(v)
def label(n): labels[n] = ORG + len(code)
def jr(op, n): b(op, 0); fixes.append((len(code) - 1, n, "r"))        # 18 always, 20 not zero, 28 zero, 38 carry
def jp(n): b(0xC3, 0, 0); fixes.append((len(code) - 2, n, "a"))
def ld_hl(n): b(0x21, 0, 0); fixes.append((len(code) - 2, n, "a"))
def ld_a(v): b(0x3E, v)
def out(port, v=None):                                                 # ldh (FF00+port), a
    if v is not None: ld_a(v)
    b(0xE0, port)
def sta(addr): b(0xEA, addr & 255, addr >> 8)
def lda(addr): b(0xFA, addr & 255, addr >> 8)

b(0xF3, 0x31, 0xFE, 0xDF)                                              # di; ld sp, DFFE
label("vb0"); b(0xF0, 0x44, 0xFE, 144); jr(0x20, "vb0")                # wait for line 144, then screen off
out(0x40, 0)
ld_hl("tiles"); b(0x11, 0x00, 0x80, 0x06, 16 * 10)                      # tiles -> 8000
label("cp"); b(0x2A, 0x12, 0x13, 0x05); jr(0x20, "cp")
b(0x21, 0x00, 0x98, 0x01, 0x00, 0x04)                                  # clear map 9800, 400h bytes
label("clr"); b(0xAF, 0x22, 0x0B, 0x78, 0xB1); jr(0x20, "clr")
b(0x21, 0x00, 0xFE, 0x06, 160)                                         # clear sprites
label("oam"); b(0xAF, 0x22, 0x05); jr(0x20, "oam")
ld_hl("text"); b(0x11, 0x00 + 32 * 4 + 5, 0x98, 0x06, 11)
label("tx"); b(0x2A, 0x12, 0x13, 0x05); jr(0x20, "tx")
for i, v in enumerate(b"NZBT"): ld_a(v); sta(0xC000 + i)
b(0xAF); sta(0xC004); sta(0xC006); sta(0xC007)
ld_a(80); sta(0xC010); ld_a(88); sta(0xC011)                           # square x, y
ld_a(0x0A); sta(0x0000)                                                # cartridge save on
lda(0xA001); b(0xFE, 0x5A); jr(0x28, "saved")                          # first power on: count = 0
b(0xAF); sta(0xA000); ld_a(0x5A); sta(0xA001)
label("saved")
out(0x26, 0x80); out(0x25, 0x11); out(0x24, 0x77)                      # sound on
out(0x47, 0xE4); out(0x48, 0xE4); out(0x40, 0x93)                      # palettes, screen on

label("loop")
label("w1"); b(0xF0, 0x44, 0xFE, 144); jr(0x28, "w1")
label("w2"); b(0xF0, 0x44, 0xFE, 144); jr(0x20, "w2")
lda(0xC006); b(0x3C); sta(0xC006)
out(0x00, 0x20); b(*[0xF0, 0x00] * 4); b(0x2F, 0xE6, 0x0F, 0x47)       # cross -> b, low nibble
out(0x00, 0x10); b(*[0xF0, 0x00] * 6); b(0x2F, 0xE6, 0x0F, 0xCB, 0x37, 0xB0, 0x47)   # buttons -> high nibble
out(0x00, 0x30)
lda(0xC004); b(0x4F, 0x78); sta(0xC004)                                # c = last frame, b = now
b(0x21, 0x07, 0xC0, 0x7E, 0xB0, 0x77)                                  # ever held |= b
b(0x79, 0x2F, 0xA0, 0xE6, 0x10); jr(0x28, "noA")                       # A newly pressed: count and beep
lda(0xA000); b(0x3C); sta(0xA000)
out(0x11, 0x80); out(0x12, 0xF3); out(0x13, 0x00); out(0x14, 0x87)
label("noA")
lda(0xA000); sta(0xC005)
b(0x21, 0x10, 0xC0)                                                    # move the square
b(0xCB, 0x40); jr(0x28, "nr"); b(0x34); label("nr")
b(0xCB, 0x48); jr(0x28, "nl"); b(0x35); label("nl")
b(0x23)
b(0xCB, 0x50); jr(0x28, "nu"); b(0x35); label("nu")
b(0xCB, 0x58); jr(0x28, "nd"); b(0x34); label("nd")
lda(0xC011); sta(0xFE00); lda(0xC010); sta(0xFE01); ld_a(9); sta(0xFE02)
b(0x16, 0xE4, 0xCB, 0x68); jr(0x28, "pal"); b(0x16, 0x1B)              # B held: inverted palette
label("pal"); b(0x7A, 0xE0, 0x47)
jp("loop")

label("tiles")
for ch in TILES:
    for row in FONT[ch]: b(row, row)
b(*[0xFF, 0xFF] * 8)                                                   # tile 9: the square
label("text"); b(*[TILES.index(c) for c in "NIZBOT TEST"])

for at, name, kind in fixes:
    t = labels[name]
    if kind == "r":
        d = t - (ORG + at + 1); assert -128 <= d < 128; code[at] = d & 255
    else: code[at], code[at + 1] = t & 255, t >> 8

rom = bytearray(0x8000)
rom[0x100:0x104] = bytes([0x00, 0xC3, 0x50, 0x01])
rom[0x134:0x13F] = b"NIZBOT TEST"
rom[0x147], rom[0x148], rom[0x149] = 0x03, 0x00, 0x02                  # simple mapper + save memory + battery, 32 KB, 8 KB
rom[ORG:ORG + len(code)] = code
rom[0x14D] = (-sum(rom[0x134:0x14D]) - 25) & 255
s = sum(rom) & 0xFFFF; rom[0x14E], rom[0x14F] = s >> 8, s & 255
big = lambda *v: b"".join(x.to_bytes(4, "big") for x in v)
rom += b"MBC1" + bytes([1, 0, 0, 0]) + big(0x8000, 0x2000) + bytes(32) + big(0x40, 1, 0) + b"GBX!"      # the label
open(sys.argv[1], "wb").write(rom)
print(sys.argv[1], len(rom), "bytes, code", len(code))
