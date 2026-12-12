"""How is the zero block 0x8009A28C..0x8009A8E4 of STSTATUS used? Lists every access to addresses in/near it (read-only)."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
LO, HI = int(sys.argv[2], 16), int(sys.argv[3], 16)
buf = disc.read(897, 99780)
BASE = 0x80082448
n = len(buf) // 4
W = struct.unpack("<%dI" % n, buf[:n * 4])
MEM = {0x20: "lb", 0x21: "lh", 0x23: "lw", 0x24: "lbu", 0x25: "lhu", 0x28: "sb", 0x29: "sh", 0x2B: "sw", 0x09: "addiu", 0x0D: "ori"}
seen = []
for i, w in enumerate(W):
    if w >> 26 != 0x0F or (w & 0xFFFF) not in (0x8009, 0x800A):
        continue
    known = {w >> 16 & 31: (w & 0xFFFF) << 16}
    for j in range(i + 1, min(i + 10, n)):
        x = W[j]
        op, rs, rt = x >> 26, x >> 21 & 31, x >> 16 & 31
        simm = sx(x & 0xFFFF)
        if rs in known and op in MEM:
            a = (known[rs] + (simm if op != 0x0D else x & 0xFFFF)) & 0xFFFFFFFF
            if op in (0x09, 0x0D):
                known[rt] = a
                if LO - 0x20 <= a < HI: seen.append((BASE + j * 4, MEM[op] + " (address taken)", a))
                continue
            if LO - 0x20 <= a < HI: seen.append((BASE + j * 4, MEM[op], a))
        if op in (0x09, 0x23, 0x0F, 0x0D) and rt in known and not (op in (9, 0xD) and rs == rt):
            known.pop(rt, None)
print("accesses:")
for ad, kind, a in seen:
    print(f"  {ad:08x} {kind:22s} -> {a:#x}")
ptrs = [BASE + i * 4 for i, w in enumerate(W) if LO - 0x20 <= w < HI]
print("pointer words to the block:", [hex(p) for p in ptrs])
