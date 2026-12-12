"""Finds exe code that loads words from the overlay header (0x80082448 + 4k): that is the overlay dispatcher."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
exe = disc.read(24, 919552)[0x800:]
EB = 0x80010000
n = len(exe) // 4
W = struct.unpack("<%dI" % n, exe[:n * 4])
hits = []
for i, w in enumerate(W):
    if w >> 26 == 0x0F and (w & 0xFFFF) == 0x8008:
        reg = w >> 16 & 31
        for j in range(i + 1, min(i + 6, n)):
            x = W[j]
            if x >> 26 in (0x23, 0x21, 0x25, 0x09) and (x >> 21 & 31) == reg:
                v = 0x80080000 + sx(x & 0xFFFF)
                if 0x80082448 <= v < 0x80082500: hits.append((EB + j * 4, hex(v), dis(x, 0)))
print("exe code reading the overlay header:", hits)
if hits:
    a = int(hits[0][0])
    starts = [k for k, w in enumerate(W) if w >> 16 == 0x27BD and w & 0x8000]
    f = max(s for s in starts if EB + s * 4 <= a)
    print(f"--- around {a:#x} (function prologue {EB + f * 4:#x})")
    for ad, w, t in disasm(exe, EB, EB + f * 4 - 12, EB + f * 4 + 0x1c0):
        print(f"{ad:08x} {w:08x} {t}")
