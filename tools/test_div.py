"""Runs the three-member EXP branch (0x80085120..0x80085154) from both images."""
import struct, sys

def branch(path, exp):
    with open(path, "rb") as f:
        f.seek(794 * 2352 + 24 + 968 + 0x80085120 - 0x80085010)
        code = struct.unpack("<13I", f.read(52))
    r = [0] * 32
    r[3], r[5], hi, pending = 0x80080000, 0x55550000, 0, None
    for w in code:
        op, rs, rt, rd, sh, fn = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w >> 6 & 31, w & 63
        imm = w & 0xFFFF
        a, b, load, wr = r[rs], r[rt], None, None
        if w == 0: pass
        elif op == 0x0F: wr = (rt, imm << 16)
        elif op == 0x21: load = (rt, 0)                       # lh: digimon id (table row 0)
        elif op == 0x09: wr = (rt, a + imm)
        elif op == 0x0D: wr = (rt, a | imm)
        elif op == 0x23: load = (rt, exp)                     # lw: EXP column of the reward table
        elif fn == 0x00: wr = (rd, b << sh)
        elif fn == 0x21: wr = (rd, a + b)
        elif fn == 0x23: wr = (rd, a - b)
        elif fn == 0x03: wr = (rd, (b - (1 << 32) if b >> 31 else b) >> sh)
        elif fn == 0x18: hi = (a * b) >> 32
        elif fn == 0x10: wr = (rd, hi)
        else: raise ValueError(hex(w))
        if pending and not (wr and wr[0] == pending[0]):
            r[pending[0]] = pending[1]
        if wr and wr[0]:
            r[wr[0]] = wr[1] & 0xFFFFFFFF
        pending = load
    return r[21]                              # s5 = EXP delivered to each member

values = [0, 1, 2, 3, 10, 100, 999, 12345, 999999]
before = [branch(sys.argv[1], v) for v in values]
after = [branch(sys.argv[2], v) for v in values]
print("battle EXP :", values)
print("original   :", before)
print("patched    :", after)
assert before == [v // 3 for v in values] and after == values
print("OK")

