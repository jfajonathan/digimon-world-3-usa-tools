"""Lists every reference (jal/j/branch/pointer/lui+addiu) to ANY address inside a RAM range, from the exe and overlays.

usage: python rangerefs.py image.bin 80024694 800248c0
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
LO, HI = int(sys.argv[2], 16), int(sys.argv[3], 16)
files = {"exe": (disc.read(24, 919552)[0x800:], 0x80010000)}
for n, (lba, size) in FILES.items():
    files[n] = (disc.read(lba, size), 0x80082448)
files["FIELDSTG"] = (disc.read(556, 100168), 0x80082448)
files["FIGHTSTG"] = (disc.read(605, 135352), 0x80082448)
files["STITSHOP"] = (disc.read(862, 41916), 0x80082448)
files["STGTRAIN"] = (disc.read(841, 41928), 0x80082448)
inr = lambda a: LO <= a < HI
for name, (buf, base) in files.items():
    n = len(buf) // 4
    W = struct.unpack("<%dI" % n, buf[:n * 4])
    out = []
    for i, w in enumerate(W):
        pc = base + i * 4
        op = w >> 26
        if op in (2, 3):
            t = (pc & 0xF0000000) | (w & 0x3FFFFFF) << 2
            if inr(t) and not inr(pc): out.append((pc, "jal" if op == 3 else "j", t))
        elif op in (1, 4, 5, 6, 7):
            t = pc + 4 + sx(w & 0xFFFF) * 4
            if inr(t) and not inr(pc): out.append((pc, "branch", t))
        if inr(w) and w & 3 == 0: out.append((pc, "pointer word", w))
        if op == 0x0F:
            for j in range(i + 1, min(i + 8, n)):
                x = W[j]
                if x >> 26 in (0x09, 0x0D) and (x >> 21 & 31) == (w >> 16 & 31):
                    v = ((w & 0xFFFF) << 16) + (sx(x & 0xFFFF) if x >> 26 == 9 else x & 0xFFFF)
                    if inr(v & 0xFFFFFFFF) and not inr(pc): out.append((pc, "lui+imm", v & 0xFFFFFFFF))
    # also: code that falls into the range from the instruction before it (no jr ra / j / jr before LO)
    if name == "exe":
        prev = struct.unpack_from("<I", buf, LO - base - 4)[0], struct.unpack_from("<I", buf, LO - base - 8)[0]
        print("exe words just before the range:", [f"{p:08x}" for p in prev], "->", [dis(p, 0) for p in prev])
    print(f"{name}: {len(out)} refs", [(hex(a), k, hex(t)) for a, k, t in out[:8]])
