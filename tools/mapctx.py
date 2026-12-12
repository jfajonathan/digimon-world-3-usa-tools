import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
BASE = 0x80082448
buf = disc.read(897, 99780)
n = len(buf) // 4
W = struct.unpack("<%dI" % n, buf[:n * 4])
hits = [i for i, w in enumerate(W) if w >> 26 in (0x23, 0x2B) and (w & 0xFFFF) in (384, 388)]
print("accesses:", [(hex(BASE + i * 4), dis(W[i], 0)) for i in hits])
want = [int(x, 16) for x in sys.argv[2:]]
for a in want:
    print(f"==== around {a:#x}")
    for ad, w, t in disasm(buf, BASE, a - 0x30, a + 0x50):
        print(f"{ad:08x} {w:08x} {t}")
