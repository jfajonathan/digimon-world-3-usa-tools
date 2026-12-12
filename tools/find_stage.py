"""Finds code that reads/writes the world-state struct fields at 0x8004851C..0x8004852C (read-only scan)."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
T0, T1 = 0x8004851C, 0x80048530
MEM = {0x20, 0x21, 0x23, 0x24, 0x25, 0x28, 0x29, 0x2B}
targets = {"exe": (disc.read(24, 919552)[0x800:], 0x80010000)}
for n in ("FIELDSTG", "STPLNMET", "STSTATUS", "STAGSLCT", "CNTY_SEL", "STGDGLAB", "STITSHOP", "FIGHTSTG", "WFIGHTMN"):
    lba, size = {"FIELDSTG": (556, 100168), "STPLNMET": (883, 27708), "STSTATUS": (897, 99780), "STAGSLCT": (709, 19188),
                 "CNTY_SEL": (553, 5956), "STGDGLAB": (802, 53644), "STITSHOP": (862, 41916),
                 "FIGHTSTG": (605, 135352), "WFIGHTMN": (946, 20600)}[n]
    targets[n] = (disc.read(lba, size), 0x80082448)
for name, (buf, base) in targets.items():
    n = len(buf) // 4
    W = struct.unpack("<%dI" % n, buf[:n * 4])
    hits = []
    for i, w in enumerate(W):
        if w >> 26 != 0x0F or (w & 0xFFFF) not in (0x8004, 0x8005):
            continue
        known = {w >> 16 & 31: (w & 0xFFFF) << 16}
        for j in range(i + 1, min(i + 30, n)):
            x = W[j]
            op, rs, rt = x >> 26, x >> 21 & 31, x >> 16 & 31
            simm = sx(x & 0xFFFF)
            if rs in known:
                if op in (0x09, 0x0D):
                    known[rt] = known[rs] + (simm if op == 9 else x & 0xFFFF)
                    continue
                if op in MEM and T0 <= (known[rs] + simm) & 0xFFFFFFFF < T1:
                    hits.append((base + j * 4, dis(x, 0), (known[rs] + simm) & 0xFFFFFFFF))
            if op in (0x09, 0x23, 0x0F, 0x0D) and rt in known and not (op == 0x09 and rs == rt):
                known.pop(rt, None)
    print(f"{name}: {len(hits)} direct hits")
    for a, t, ad in hits[:14]:
        print(f"   {a:08x} {t:28s} -> {ad:08x}")
