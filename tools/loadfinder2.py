"""Finds code that reads the LBA table (0x800450C0..) through the 0x80044744 base: loads with offsets 2400..3600."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
exe = disc.read(24, 919552)[0x800:]
EB = 0x80010000
n = len(exe) // 4
W = struct.unpack("<%dI" % n, exe[:n * 4])
LOA = 0x800450C0 - 0x80044744          # table offset from the 0x80044744 base = 2428
hits = [(EB + i * 4, dis(w, 0)) for i, w in enumerate(W) if w >> 26 in (0x23, 0x21, 0x25) and 2400 <= (w & 0xFFFF) <= 3700]
print("loads with offset 2400..3700:", len(hits))
for a, t in hits[:30]:
    print(f"   {a:08x} {t}")
starts = [i for i, w in enumerate(W) if w >> 16 == 0x27BD and w & 0x8000]
if hits:
    a = hits[0][0]
    f = max(s for s in starts if EB + s * 4 <= a)
    print(f"--- function around {a:#x}, prologue at {EB + f * 4:#x}")
    for ad, w, t in disasm(exe, EB, EB + f * 4 - 8, EB + f * 4 + 0x120):
        print(f"{ad:08x} {w:08x} {t}")
