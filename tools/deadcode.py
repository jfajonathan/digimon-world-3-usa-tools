"""Finds functions of an overlay that nothing refers to (no jal, no pointer word, no lui/addiu address) - read-only."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
name = sys.argv[2] if len(sys.argv) > 2 else "STSTATUS"
lba, size = FILES[name]
buf = disc.read(lba, size)
BASE = 0x80082448
n = len(buf) // 4
W = struct.unpack("<%dI" % n, buf[:n * 4])
starts = [i for i, w in enumerate(W) if w >> 16 == 0x27BD and w & 0x8000]
refs = set()
for i, w in enumerate(W):
    if w >> 26 == 3: refs.add((w & 0x3FFFFFF) << 2 | 0x80000000)
    if 0x80082448 <= w < 0x8009AA0C: refs.add(w)
    if w >> 26 == 0x0F and (w & 0xFFFF) in range(0x8008, 0x800A):
        for j in range(i + 1, min(i + 8, n)):
            x = W[j]
            if x >> 26 in (0x09, 0x0D) and (x >> 21 & 31) == (w >> 16 & 31):
                refs.add(((w & 0xFFFF) << 16) + (sx(x & 0xFFFF) if x >> 26 == 9 else x & 0xFFFF))
ends = starts[1:] + [n]
print(f"{name}: {len(starts)} functions")
dead = []
for s, e in zip(starts, ends):
    a = BASE + s * 4
    # function body ends at the first 'jr ra' + delay slot before the next prologue
    if a not in refs:
        dead.append((a, (e - s) * 4))
print("never referenced (address, bytes to next function):")
for a, ln in dead:
    print(f"   {a:08x}  {ln:5d}")
print("total bytes in unreferenced functions:", sum(l for _, l in dead))
