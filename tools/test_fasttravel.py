"""Simulates the fast-travel routine as written in a patched image against the destination table.

usage: python test_fasttravel.py "patched.bin"
"""
import os, struct, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
sys.path.insert(0, os.path.join(here, "..", "patches"))
from mips import Disc, REG
import patch_fast_travel as P

import overlay_loc as L
disc = Disc(sys.argv[1])
lba, cnt = L.location(sys.argv[1])                  # works on the original layout and on the extended one
file = disc.read(lba, cnt * 2048)                   # whole sectors, as the game loads them
mem_code = {P.BASE + i: b for i, b in enumerate(file)}
HOOK_OFF = P.HOOK - P.BASE
hook = struct.unpack_from("<2I", file, HOOK_OFF)
print("hook words:", [f"{w:08x}" for w in hook])
assert hook[0] >> 26 == 3 and ((hook[0] & 0x3FFFFFF) << 2 | 0x80000000) == P.END, "hook must jal to the routine"
assert hook[1] == 0x02402021, "delay slot must be move a0,s2"

def run(obj_ram, mem, entry):
    regs = [0] * 32
    regs[4] = obj_ram
    regs[31] = 0xDEAD0000
    pc = entry
    def r32(a):
        if a in mem: return mem[a]
        return struct.unpack_from("<I", file, a - P.BASE)[0]
    def rd(a, size, signed=False):
        base = a & ~3
        w = r32(base) if size == 4 else r32(a & ~3)
        if size == 4: return w
        sh = (a & 2) * 8
        v = (w >> sh) & 0xFFFF
        return v - 0x10000 if signed and v & 0x8000 else v
    def wr(a, v, size):
        if size == 4: mem[a] = v & 0xFFFFFFFF
        else:
            w = r32(a & ~3)
            sh = (a & 2) * 8
            mem[a & ~3] = (w & ~(0xFFFF << sh) | (v & 0xFFFF) << sh) & 0xFFFFFFFF
    sgn = lambda v: v - (1 << 32) if v >> 31 else v
    npc = pc + 4
    pending = None                     # R3000 load delay: a loaded value is visible one instruction later
    for _ in range(500):
        w = r32(pc)
        loaded, pending_now = pending, None
        op, rs, rt, rd_, sh, fn = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w >> 6 & 31, w & 63
        imm = w & 0xFFFF
        simm = imm - 0x10000 if imm & 0x8000 else imm
        a, b = regs[rs], regs[rt]
        nxt, wrt = npc + 4, None
        if w == 0: pass
        elif op == 0:
            if fn == 0x00: wrt = (rd_, b << sh)
            elif fn == 0x02: wrt = (rd_, b >> sh)
            elif fn == 0x21: wrt = (rd_, a + b)
            elif fn == 0x24: wrt = (rd_, a & b)
            elif fn == 0x08: nxt = a
            else: raise ValueError(hex(w))
        elif op in (4, 5):
            if (a == b) == (op == 4): nxt = npc + simm * 4
        elif op == 0x09: wrt = (rt, a + simm)
        elif op == 0x0A: wrt = (rt, int(sgn(a) < simm))
        elif op == 0x0B: wrt = (rt, int(a < (simm & 0xFFFFFFFF)))
        elif op == 0x0D: wrt = (rt, a | imm)
        elif op == 0x0F: wrt = (rt, imm << 16)
        elif op == 0x23: pending_now = (rt, rd((a + simm) & 0xFFFFFFFF, 4))
        elif op == 0x21: pending_now = (rt, rd((a + simm) & 0xFFFFFFFF, 2, True))
        elif op == 0x2B: wr((a + simm) & 0xFFFFFFFF, b, 4)
        elif op == 0x29: wr((a + simm) & 0xFFFFFFFF, b, 2)
        else: raise ValueError(hex(w))
        if loaded and not (wrt and wrt[0] == loaded[0]):
            regs[loaded[0]] = loaded[1] & 0xFFFFFFFF
        if wrt and wrt[0]: regs[wrt[0]] = wrt[1] & 0xFFFFFFFF
        pending = pending_now
        pc, npc = npc, nxt
        if pc == 0xDEAD0000:
            return
    raise RuntimeError("did not return")

OBJ = 0x80100000
def scenario(loc, unlocked, cur_stage, hovering=True):
    mem = {OBJ + 388: 1 if hovering else 0, OBJ + 392: loc, P.STRUCT: cur_stage, P.STRUCT + 4: 0x1111,
           P.STRUCT + 8: 0x2222, OBJ + 12: 0}
    for i in range(46):
        mem[OBJ + 172 + 4 * i] = 1 if (i + 1) in unlocked else 0
    run(OBJ, mem, P.END)
    return mem

bad = 0
for loc, stage, alt, x, z in P.TABLE:
    for cur, want in ((0x202, stage), (0x2A0, alt)):
        m = scenario(loc, {loc}, cur)
        got = (m[P.STRUCT] & 0xFFFF, m[P.STRUCT + 4], m[P.STRUCT + 8], m[OBJ + 12])
        if got != (want, x, z, 3):
            bad += 1
            print("MISMATCH", loc, hex(cur), [hex(v) for v in got], (hex(want), hex(x), hex(z)))
print("46 locations x 2 servers checked, mismatches:", bad)
m = scenario(0x14, set(), 0x202)       # icon not unlocked
assert m[P.STRUCT + 4] == 0x1111 and m[OBJ + 12] == 3, "locked icon must not warp"
m = scenario(0x14, set(range(1, 47)), 0x202, hovering=False)   # cursor on nothing (stale id left in +392)
assert m[P.STRUCT + 4] == 0x1111 and m[OBJ + 12] == 3, "no icon must not warp"
for bad_id in (0, 47, 0xFFFF):                                    # ids outside 1..46 must be ignored
    m = scenario(bad_id, set(range(1, 47)), 0x202)
    assert m[P.STRUCT + 4] == 0x1111 and m[OBJ + 12] == 3, f"id {bad_id} must not warp"
m = scenario(0x14, {0x14}, 0x202)
assert m[P.STRUCT] & 0xFFFF == 0x200 and m[P.STRUCT + 4] == 0x2D9C8 and m[P.STRUCT + 8] == 0x19064
print("locked icon and no-icon cases leave the destination untouched; unlocked Asuka City writes 0x200 / 0x2D9C8 / 0x19064")
assert bad == 0
print("OK")
