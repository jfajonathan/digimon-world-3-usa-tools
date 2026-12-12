import struct, sys, os, collections
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
BASE = 0x80082448
buf = disc.read(897, 99780)
n = len(buf) // 4
W = struct.unpack("<%dI" % n, buf[:n * 4])
# pattern: "addiu a1,zero,K" followed within 4 insns by "lw v1,1032(s1)"
by = collections.defaultdict(list)
for i, w in enumerate(W):
    if w >> 16 == 0x2405 and (w & 0xFFFF) <= 15:           # addiu a1,zero,K
        if any(W[j] & 0xFFFF == 1032 and W[j] >> 26 == 0x23 for j in range(i + 1, min(i + 4, n))):
            by[w & 0xFFFF].append(BASE + i * 4)
for k in sorted(by):
    print(f"button bit {k:2d}: {len(by[k])} tests:", " ".join(f"{a:08x}" for a in by[k][:40]))
