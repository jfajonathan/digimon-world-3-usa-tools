"""Finds code that touches the rookie data blocks (0x80048C48.., stride 988) in overlays and the exe (read-only)."""
import struct, sys, os, collections
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
LO, HI = 0x80048C00, 0x8004A800
MEM = {0x20: "lb", 0x21: "lh", 0x23: "lw", 0x24: "lbu", 0x25: "lhu", 0x28: "sb", 0x29: "sh", 0x2B: "sw", 0x09: "addiu"}
sources = {"exe": (disc.read(24, 919552)[0x800:], 0x80010000)}
for n in ("STGDGLAB", "STSTATUS", "FIELDSTG", "FIGHTSTG", "STFGTREP", "STITSHOP", "STGTRAIN"):
    lba, size = {"STGDGLAB": (802, 53644), "STSTATUS": (897, 99780), "FIELDSTG": (556, 100168), "FIGHTSTG": (605, 135352),
                 "STFGTREP": (789, 25932), "STITSHOP": (862, 41916), "STGTRAIN": (841, 41928)}[n]
    sources[n] = (disc.read(lba, size), 0x80082448)
only = sys.argv[2:] or list(sources)
for name in only:
    buf, base = sources[name]
    n = len(buf) // 4
    W = struct.unpack("<%dI" % n, buf[:n * 4])
    hits = []
    for i, w in enumerate(W):
        if w >> 26 != 0x0F or (w & 0xFFFF) not in (0x8004, 0x8005):
            continue
        known = {w >> 16 & 31: (w & 0xFFFF) << 16}
        for j in range(i + 1, min(i + 10, n)):
            x = W[j]
            op, rs, rt = x >> 26, x >> 21 & 31, x >> 16 & 31
            simm = sx(x & 0xFFFF)
            if rs in known and op in MEM:
                a = (known[rs] + simm) & 0xFFFFFFFF
                if op == 0x09:
                    known[rt] = a
                    if LO <= a < HI: hits.append((base + j * 4, "addiu base", a))
                    continue
                if LO <= a < HI: hits.append((base + j * 4, MEM[op], a))
            if op in (0x09, 0x23, 0x0F, 0x0D) and rt in known and not (op == 0x09 and rs == rt):
                known.pop(rt, None)
    print(f"{name}: {len(hits)} references into the rookie blocks:", [(hex(a), k, hex(t)) for a, k, t in hits[:10]])
