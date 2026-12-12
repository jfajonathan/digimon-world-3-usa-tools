import sys
sys.path.insert(0, sys.argv[2])
from mips import *

d = Disc(sys.argv[1])
for name in ("STFGTREP", "STSTATUS", "STGDGLAB"):
    buf = d.read(*FILES[name])
    n = len(buf) // 4
    W = struct.unpack("<%dI" % n, buf[:n * 4])
    targets = [(w & 0x3FFFFFF) << 2 | 0x80000000 for w in W if w >> 26 == 3]
    best = []
    for base in range(0x80080000, 0x80084000, 4):
        hit = tot = 0
        for t in targets:
            o = t - base
            if 0 <= o < len(buf) - 4:
                tot += 1
                hit += struct.unpack_from("<I", buf, o)[0] >> 16 == 0x27BD  # addiu sp,sp,-N
        if tot >= 20:
            best.append((hit / tot, hit, tot, base))
    best.sort(reverse=True)
    print(name, "jal targets:", len(targets), "best bases:", [(f"{r:.2f}", h, t, hex(b)) for r, h, t, b in best[:3]])
