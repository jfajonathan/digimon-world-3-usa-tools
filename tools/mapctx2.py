import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
BASE = 0x80082448
buf = disc.read(897, 99780)
n = len(buf) // 4
W = struct.unpack("<%dI" % n, buf[:n * 4])
print("accesses at +372:", [(hex(BASE + i * 4), dis(W[i], 0)) for i, w in enumerate(W) if w >> 26 in (0x23, 0x2B) and (w & 0xFFFF) == 372])
print("accesses at +380/+376/+392:", [(hex(BASE + i * 4), dis(W[i], 0)) for i, w in enumerate(W) if w >> 26 in (0x23, 0x2B) and (w & 0xFFFF) in (376, 380, 392)])
for rng in sys.argv[2:]:
    lo, hi = [int(x, 16) for x in rng.split("-")]
    print(f"==== {lo:#x}-{hi:#x}")
    for ad, w, t in disasm(buf, BASE, lo, hi):
        print(f"{ad:08x} {w:08x} {t}")
