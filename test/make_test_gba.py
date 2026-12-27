#!/usr/bin/env python3
"""Writes a tiny home-made .gba test cartridge (64 KB) for the touch layer. Every byte comes from this file.
SPDX-License-Identifier: GPL-3.0-or-later      usage: python3 make_test_gba.py test.gba
It is not a game: the cross moves a square, A beeps and counts in the cartridge save, B inverts the screen, L and R count too.
The header bytes where a console maker's logo would sit are left zero on purpose; mGBA does not need them.
For automatic tests, memory from 02000000 reads as in make_test_rom.py: 'N','Z','B','T', keys held now, A count, frame counter,
bits held at any time since power on, then R 1 and L 2; +10 and +11 are the square (in steps of 1 from the left, top)."""
import pathlib, re, struct, sys
exec(re.search(r"^FONT = \{.*?\n\s*\"E\".*?\}", pathlib.Path(__file__).with_name("make_test_rom.py").read_text(), re.S | re.M).group())
ORG, code, labels, fixes = 0xC0, [], {}, []
EQ, NE, AL = 0, 1, 14; AND, SUB, ADD, TST, CMP, ORR, MOV, MVN = 0, 2, 4, 8, 10, 12, 13, 15
def imm(v):
    for r in range(16):
        x = (v << 2 * r | v >> (32 - 2 * r)) & 0xFFFFFFFF
        if x < 256: return 1 << 25 | r << 8 | x
    raise ValueError(hex(v))
def lsl(r, n): return r | n << 7
def lsr(r, n): return r | n << 7 | 1 << 5
def dp(op, rd, rn, o2, cond=AL): code.append(cond << 28 | op << 21 | (op in (TST, CMP)) << 20 | rn << 16 | rd << 12 | o2)
def mov(rd, v, cond=AL): dp(MOV, rd, 0, imm(v), cond)
def big(rd, v):                                                        # any number, eight bits at a time
    mov(rd, v & 255)
    for s in (8, 16, 24):
        if v >> s & 255: dp(ORR, rd, rd, imm((v >> s & 255) << s))
def byte(load, rd, rn, off, cond=AL): code.append(cond << 28 | 0x5C << 20 | load << 20 | rn << 16 | rd << 12 | off)
def half(load, rd, rn, off, cond=AL): code.append(cond << 28 | 0x1C << 20 | load << 20 | rn << 16 | rd << 12 | (off >> 4) << 8 | 0xB0 | off & 15)
def label(n): labels[n] = len(code)
def b(n, cond=AL): fixes.append((len(code), n)); code.append(cond << 28 | 0xA << 24)
IO, RAM, SAVE, VID, PIC, COL = 4, 5, 6, 7, 8, 9                        # registers that hold addresses

for r, v in ((IO, 0x04000000), (RAM, 0x02000000), (SAVE, 0x0E000000), (VID, 0x06000000), (PIC, 0x08001000), (COL, 0x05000000)): big(r, v)
big(0, 0x0404); half(0, 0, IO, 0)                                      # one byte per dot, 240 x 160
mov(1, 0)
label("copy"); dp(ADD, 2, PIC, 1); half(1, 0, 2, 0); dp(ADD, 2, VID, 1); half(0, 0, 2, 0); dp(ADD, 1, 1, imm(2)); dp(CMP, 0, 1, imm(0x9600)); b("copy", NE)
for i, v in enumerate(b"NZBT" + bytes(5)): mov(0, v); byte(0, 0, RAM, i)
mov(0, 112); byte(0, 0, RAM, 0x10); mov(0, 100); byte(0, 0, RAM, 0x11)
byte(1, 0, SAVE, 1); dp(CMP, 0, 0, imm(0x5A)); b("saved", EQ)          # first power on: count = 0
mov(0, 0); byte(0, 0, SAVE, 0); mov(0, 0x5A); byte(0, 0, SAVE, 1)
label("saved")
mov(0, 0x80); half(0, 0, IO, 0x84); big(0, 0x1177); half(0, 0, IO, 0x80); mov(0, 2); half(0, 0, IO, 0x82)       # sound on

label("loop")
label("w1"); half(1, 0, IO, 6); dp(CMP, 0, 0, imm(160)); b("w1", EQ)
label("w2"); half(1, 0, IO, 6); dp(CMP, 0, 0, imm(160)); b("w2", NE)
byte(1, 0, RAM, 6); dp(ADD, 0, 0, imm(1)); byte(0, 0, RAM, 6)
def square(paint):                                                     # 8 x 8 dots at the square's place
    byte(1, 1, RAM, 0x10); dp(AND, 1, 1, imm(0xFE)); byte(1, 2, RAM, 0x11)
    dp(ADD, 1, 1, lsl(2, 8)); dp(SUB, 1, 1, lsl(2, 4)); mov(3, 8)       # x + 240 * y
    n = f"sq{len(code)}"; label(n)
    for i in range(0, 8, 2):
        if not paint: dp(ADD, 2, PIC, 1); half(1, 0, 2, i)
        dp(ADD, 2, VID, 1); half(0, 0, 2, i)
    dp(ADD, 1, 1, imm(240)); dp(SUB, 3, 3, imm(1)); dp(CMP, 0, 3, imm(0)); b(n, NE)
square(False)                                                          # put the background back
byte(1, 10, RAM, 4)                                                    # keys of the last picture
dp(ADD, 2, IO, imm(0x130)); half(1, 0, 2, 0); dp(MVN, 0, 0, 0)         # keys: 0 = down, so turn them round
dp(MOV, 1, 0, lsr(0, 8)); dp(AND, 1, 1, imm(3)); byte(0, 1, RAM, 8)     # R, L
dp(MOV, 1, 0, lsr(0, 4)); dp(AND, 1, 1, imm(15)); dp(AND, 0, 0, imm(15)); dp(ORR, 11, 1, lsl(0, 4)); byte(0, 11, RAM, 4)
byte(1, 0, RAM, 7); dp(ORR, 0, 0, 11); byte(0, 0, RAM, 7)              # ever held
dp(TST, 0, 11, imm(16)); b("noA", EQ); dp(TST, 0, 10, imm(16)); b("noA", NE)       # A newly pressed: count and beep
byte(1, 0, SAVE, 0); dp(ADD, 0, 0, imm(1)); byte(0, 0, SAVE, 0)
mov(0, 0); half(0, 0, IO, 0x60); big(0, 0xF380); half(0, 0, IO, 0x62); big(0, 0x8700); half(0, 0, IO, 0x64)
label("noA"); byte(1, 0, SAVE, 0); byte(0, 0, RAM, 5)
for bit, op, at, end in ((1, ADD, 0x10, 232), (2, SUB, 0x10, 0), (4, SUB, 0x11, 0), (8, ADD, 0x11, 152)):            # move the square
    n = f"m{bit}"; dp(TST, 0, 11, imm(bit)); b(n, EQ); byte(1, 0, RAM, at); dp(CMP, 0, 0, imm(end)); dp(op, 0, 0, imm(1), NE); byte(0, 0, RAM, at); label(n)
big(0, 0x0101); square(True)
mov(0, 0); big(1, 0x7FFF); dp(TST, 0, 11, imm(32)); half(0, 0, COL, 0, EQ); half(0, 1, COL, 2, EQ); half(0, 1, COL, 0, NE); half(0, 0, COL, 2, NE)     # B held: black and white swap
b("loop")

for at, n in fixes: code[at] |= (labels[n] - at - 2) & 0xFFFFFF
rom = bytearray(0x10000); rom[0:4] = struct.pack("<I", 0xEA000000 | (ORG - 8) >> 2)
rom[0xA0:0xAB] = b"NIZBOT TEST"; rom[0xB2] = 0x96; rom[0xBD] = -(sum(rom[0xA0:0xBD]) + 0x19) & 255
rom[ORG:ORG + 4 * len(code)] = struct.pack(f"<{len(code)}I", *code); assert ORG + 4 * len(code) < 0x1000
for i, c in enumerate("NIZBOT TEST"):                                  # the picture behind it: the words
    for y in range(8):
        for x in range(8): rom[0x1000 + (40 + y) * 240 + 76 + 8 * i + x] = FONT[c][y] >> (7 - x) & 1
open(sys.argv[1], "wb").write(rom)
print(sys.argv[1], len(rom), "bytes, code", 4 * len(code))
