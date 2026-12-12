"""Tiny R3000 interpreter (load delay + branch delay) to compare original vs patched block."""
import struct, sys, itertools

BASE, RET, FLAGS, S4 = 0x80085010, 0x80085088, 0x80042796, 0x80100000
OFF = 794 * 2352 + 24 + 968

def run(code, flags):
    mem = {FLAGS + i: v for i, v in enumerate(flags)}
    r = [0] * 32
    r[20] = S4
    word70 = 0
    pc, npc, pending = BASE, BASE + 4, None
    for _ in range(2000):
        if pc == RET:
            return [mem[FLAGS + i] for i in range(12)], r[6], word70
        w = struct.unpack_from("<I", code, pc - BASE)[0]
        op, rs, rt, rd, sh, fn = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w >> 6 & 31, w & 63
        imm = w & 0xFFFF
        simm = imm - 0x10000 if imm & 0x8000 else imm
        a, b = r[rs], r[rt]
        nxt = npc + 4
        load = wr = None
        if op == 0:
            if fn == 0x21: wr = (rd, a + b)
            elif fn == 0x23: wr = (rd, a - b)
            elif fn == 0x2A: wr = (rd, int(a < b))
            elif fn == 0x02: wr = (rd, b >> sh)
            elif fn == 0x00: wr = (rd, b << sh)
            else: raise ValueError(hex(w))
        elif op == 0x02: nxt = 0x80000000 | (w & 0x03FFFFFF) << 2
        elif op in (4, 5):
            if (a == b) == (op == 4): nxt = npc + simm * 4
        elif op == 0x09: wr = (rt, a + simm)
        elif op == 0x0A: wr = (rt, int(a < simm))
        elif op == 0x0C: wr = (rt, a & imm)
        elif op == 0x0D: wr = (rt, a | imm)
        elif op == 0x0F: wr = (rt, imm << 16)
        elif op == 0x24: load = (rt, mem[(a + simm) & 0xFFFFFFFF])
        elif op == 0x23: assert (a + simm) == S4 + 0x70; load = (rt, word70)
        elif op == 0x28: mem[(a + simm) & 0xFFFFFFFF] = b & 0xFF
        elif op == 0x2B: assert (a + simm) == S4 + 0x70; word70 = b
        else: raise ValueError(hex(w))
        if pending and not (wr and wr[0] == pending[0]):
            r[pending[0]] = pending[1]
        if wr and wr[0]:
            r[wr[0]] = wr[1] & 0xFFFFFFFF
        pending = load
        pc, npc = npc, nxt
    raise RuntimeError("did not return")

def block(path):
    with open(path, "rb") as f:
        f.seek(OFF)
        return f.read(0x78)

orig, new = block(sys.argv[1]), block(sys.argv[2])
want = run(orig, [1] * 12)
print("original game, everyone participated (flags, rookies, digivolutions):", want)
bad = [c for c in itertools.product((0, 1), repeat=12) if run(new, list(c)) != want]
print("patched: input combinations tested = 4096, mismatches =", len(bad))
print("original game, only member 1:", run(orig, [1] + [0] * 11)[1:])
