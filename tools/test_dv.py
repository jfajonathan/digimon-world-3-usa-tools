"""Runs the DVEXP division (0x80086040..0x800860d8) from a disc image."""
import struct, sys

def raw(u):
    return u // 2048 * 2352 + 24 + u % 2048

def run(path, dvexp, level, slots):
    with open(path, "rb") as f:
        code = {}
        for a in range(0x80086040, 0x800860d8, 4):
            f.seek(raw(0x18D3C8 + a - 0x80085010))
            code[a] = struct.unpack("<I", f.read(4))[0]
    r = [0] * 32
    r[16], r[7], r[2] = dvexp, slots, 0x80100000
    hi = lo = 0
    pc, npc = 0x80086040, 0x80086044
    signed = lambda v: v - (1 << 32) if v >> 31 else v
    while pc != 0x800860d8:
        w = code[pc]
        op, rs, rt, rd, sh, fn = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w >> 6 & 31, w & 63
        imm = w & 0xFFFF
        simm = imm - 0x10000 if imm & 0x8000 else imm
        a, b, wr, nxt = r[rs], r[rt], None, npc + 4
        if w == 0: pass
        elif op == 0 and fn == 0x00: wr = (rd, b << sh)
        elif op == 0 and fn == 0x03: wr = (rd, signed(b) >> sh)
        elif op == 0 and fn == 0x21: wr = (rd, a + b)
        elif op == 0 and fn == 0x23: wr = (rd, a - b)
        elif op == 0 and fn == 0x18:
            p = signed(a) * signed(b); hi, lo = (p >> 32) & 0xFFFFFFFF, p & 0xFFFFFFFF
        elif op == 0 and fn == 0x1A:
            if b: lo = a // b
        elif op == 0 and fn == 0x10: wr = (rd, hi)
        elif op == 0 and fn == 0x12: wr = (rd, lo)
        elif op == 0x01:                          # bltz (rt=0) / bgez (rt=1)
            if (signed(a) < 0) == (rt == 0): nxt = npc + simm * 4
        elif op == 0x02: nxt = 0x80000000 | (w & 0x03FFFFFF) << 2
        elif op in (4, 5):
            if (a == b) == (op == 4): nxt = npc + simm * 4
        elif op == 0x09: wr = (rt, a + simm)
        elif op == 0x0A: wr = (rt, int(signed(a) < simm))
        elif op == 0x0D: wr = (rt, a | imm)
        elif op == 0x0F: wr = (rt, imm << 16)
        elif op == 0x21: wr = (rt, level)         # lh a0,28(v0): level
        else: raise ValueError(hex(w))
        if wr and wr[0]:
            r[wr[0]] = wr[1] & 0xFFFFFFFF
        pc, npc = npc, nxt
    return r[16]

cases = [(d, lv) for d in (1, 5, 20, 100, 999) for lv in (5, 20, 50, 60)]
alone = [run(sys.argv[1], d, lv, 1) for d, lv in cases]       # original game, one slot used
before = [run(sys.argv[1], d, lv, 9) for d, lv in cases]      # EXP Share without this fix
after = [run(sys.argv[2], d, lv, 9) for d, lv in cases]       # patched image
assert after == alone, (alone, after)
assert before == [v // 9 for v in alone]
print("example DVEXP 100 at level 20: alone", run(sys.argv[1], 100, 20, 1),
      "| split by 9", run(sys.argv[1], 100, 20, 9), "| patched", run(sys.argv[2], 100, 20, 9))
print("OK:", len(cases), "cases, patched equals the single-slot amount")
