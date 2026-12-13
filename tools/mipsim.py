"""Small MIPS R3000 interpreter for testing patch routines: branch delay slots, load delay slots, hooked calls.

Memory is a dict word-address -> 32-bit value on top of an optional byte-backed image (rom: {base: bytes}).
Calls to addresses in `hooks` run a Python callable(cpu) instead and then return to $ra.
"""
import struct


class CPU:
    def __init__(self, images=None, hooks=None):
        self.r = [0] * 32
        self.mem = {}
        self.images = images or {}
        self.hooks = hooks or {}
        self.calls = []

    # -- memory ---------------------------------------------------------------------------------------
    def word(self, a):
        a &= 0xFFFFFFFF
        if a in self.mem:
            return self.mem[a]
        for base, data in self.images.items():
            if base <= a < base + len(data):
                return struct.unpack_from("<I", data, a - base)[0]
        return 0

    def load(self, a, size, signed=False):
        w = self.word(a & ~3)
        if size == 4:
            return w
        sh = (a & 3) * 8
        v = (w >> sh) & (0xFFFF if size == 2 else 0xFF)
        top = 0x8000 if size == 2 else 0x80
        return v - (top << 1) if signed and v & top else v

    def store(self, a, v, size):
        base = a & ~3
        if size == 4:
            self.mem[base] = v & 0xFFFFFFFF
            return
        sh = (a & 3) * 8
        mask = (0xFFFF if size == 2 else 0xFF) << sh
        self.mem[base] = (self.word(base) & ~mask | (v << sh) & mask) & 0xFFFFFFFF

    def set_half(self, a, v): self.store(a, v & 0xFFFF, 2)
    def set_word(self, a, v): self.store(a, v, 4)

    # -- execution ------------------------------------------------------------------------------------
    def run(self, entry, ra=0xDEAD0000, max_steps=100000):
        r = self.r
        r[31] = ra
        pc, npc = entry, entry + 4
        pending = None
        sgn = lambda v: v - (1 << 32) if v >> 31 else v
        for _ in range(max_steps):
            if pc == ra:
                return
            if pc in self.hooks and pc != entry:        # a call into hooked code
                self.calls.append((pc, [r[4], r[5], r[6]]))
                self.hooks[pc](self)
                r[2] &= 0xFFFFFFFF
                pc, npc = r[31], r[31] + 4
                pending = None
                continue
            w = self.word(pc)
            op, rs, rt, rd, sh, fn = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w >> 6 & 31, w & 63
            imm = w & 0xFFFF
            simm = imm - 0x10000 if imm & 0x8000 else imm
            a, b = r[rs], r[rt]
            nxt, wrt, load = npc + 4, None, None
            link = None
            if w == 0:
                pass
            elif op == 0:
                if fn == 0x00: wrt = (rd, b << sh)
                elif fn == 0x02: wrt = (rd, b >> sh)
                elif fn == 0x03: wrt = (rd, sgn(b) >> sh)
                elif fn == 0x04: wrt = (rd, b << (a & 31))
                elif fn == 0x06: wrt = (rd, b >> (a & 31))
                elif fn == 0x07: wrt = (rd, sgn(b) >> (a & 31))
                elif fn == 0x08: nxt = a
                elif fn == 0x10: wrt = (rd, getattr(self, "hi", 0))
                elif fn == 0x12: wrt = (rd, getattr(self, "lo", 0))
                elif fn == 0x18:
                    p = (sgn(a) * sgn(b)) & 0xFFFFFFFFFFFFFFFF
                    self.hi, self.lo = p >> 32, p & 0xFFFFFFFF
                elif fn == 0x1A:
                    x, y = sgn(a), sgn(b)
                    q = abs(x) // abs(y) * (1 if (x < 0) == (y < 0) else -1) if y else 0
                    self.lo, self.hi = q & 0xFFFFFFFF, (x - q * y) & 0xFFFFFFFF
                elif fn == 0x09: nxt, link = a, (rd, pc + 8)
                elif fn == 0x21: wrt = (rd, a + b)
                elif fn == 0x23: wrt = (rd, a - b)
                elif fn == 0x24: wrt = (rd, a & b)
                elif fn == 0x25: wrt = (rd, a | b)
                elif fn == 0x26: wrt = (rd, a ^ b)
                elif fn == 0x27: wrt = (rd, ~(a | b))
                elif fn == 0x2A: wrt = (rd, int(sgn(a) < sgn(b)))
                elif fn == 0x2B: wrt = (rd, int(a < b))
                else: raise ValueError(f"{pc:#x}: unsupported {w:#010x}")
            elif op == 1:
                if (sgn(a) < 0) == (rt == 0): nxt = npc + simm * 4
            elif op in (2, 3):
                nxt = 0x80000000 | (w & 0x3FFFFFF) << 2
                if op == 3: link = (31, pc + 8)
            elif op in (4, 5):
                if (a == b) == (op == 4): nxt = npc + simm * 4
            elif op == 6:
                if sgn(a) <= 0: nxt = npc + simm * 4
            elif op == 7:
                if sgn(a) > 0: nxt = npc + simm * 4
            elif op == 0x09: wrt = (rt, a + simm)
            elif op == 0x0A: wrt = (rt, int(sgn(a) < simm))
            elif op == 0x0B: wrt = (rt, int(a < (simm & 0xFFFFFFFF)))
            elif op == 0x0C: wrt = (rt, a & imm)
            elif op == 0x0D: wrt = (rt, a | imm)
            elif op == 0x0E: wrt = (rt, a ^ imm)
            elif op == 0x0F: wrt = (rt, imm << 16)
            elif op == 0x23: load = (rt, self.load(a + simm, 4))
            elif op == 0x21: load = (rt, self.load(a + simm, 2, True) & 0xFFFFFFFF)
            elif op == 0x25: load = (rt, self.load(a + simm, 2))
            elif op == 0x20: load = (rt, self.load(a + simm, 1, True) & 0xFFFFFFFF)
            elif op == 0x24: load = (rt, self.load(a + simm, 1))
            elif op == 0x2B: self.store(a + simm, b, 4)
            elif op == 0x29: self.store(a + simm, b, 2)
            elif op == 0x28: self.store(a + simm, b, 1)
            else: raise ValueError(f"{pc:#x}: unsupported {w:#010x}")
            if pending and not ((wrt and wrt[0] == pending[0]) or (load and load[0] == pending[0])):
                r[pending[0]] = pending[1]
            if wrt and wrt[0]: r[wrt[0]] = wrt[1] & 0xFFFFFFFF
            if link and link[0]: r[link[0]] = link[1]
            pending = load
            pc, npc = npc, nxt
        raise RuntimeError("did not finish")
