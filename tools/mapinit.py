"""Finds where the world-map object's unlocked flags (+172..+352) are written in STSTATUS (read-only)."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
BASE = 0x80082448
buf = disc.read(897, 99780)
n = len(buf) // 4
W = struct.unpack("<%dI" % n, buf[:n * 4])
hits = [BASE + i * 4 for i, w in enumerate(W) if w >> 26 == 0x2B and (w & 0xFFFF) == 172 and (w >> 21 & 31) != 29]
print("sw x,172(reg):", [hex(a) for a in hits])
for a in hits:
    if 0x80096000 <= a < 0x8009A000:
        print(f"==== around {a:#x}")
        for ad, w, t in disasm(buf, BASE, a - 0x90, a + 0x60):
            print(f"{ad:08x} {t}")
