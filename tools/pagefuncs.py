"""Lists STSTATUS functions that use the digivolution-page fields (+92 cursor, +116 array) and their button tests."""
import struct, sys, os, collections
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
BASE = 0x80082448
buf = disc.read(897, 99780)
n = len(buf) // 4
W = struct.unpack("<%dI" % n, buf[:n * 4])
starts = [i for i, w in enumerate(W) if w >> 16 == 0x27BD and w & 0x8000]
def func_of(i):
    best = max((s for s in starts if s <= i), default=0)
    return BASE + best * 4
use = collections.defaultdict(lambda: collections.Counter())
for i, w in enumerate(W):
    op, off = w >> 26, w & 0xFFFF
    if op in (0x23, 0x2B) and off == 92: use[func_of(i)]["+92 " + ("lw" if op == 0x23 else "sw")] += 1
    if op in (0x21, 0x29, 0x25) and off in (116, 118, 120): use[func_of(i)]["+116 arr"] += 1
    if op in (0x23, 0x2B) and off == 88: use[func_of(i)]["+88"] += 1
# button tests (bit index via addiu a1,zero,K followed by lw ...,1032)
for i, w in enumerate(W):
    if w >> 16 == 0x2405 and (w & 0xFFFF) <= 15 and any(W[j] & 0xFFFF == 1032 and W[j] >> 26 == 0x23 for j in range(i + 1, min(i + 4, n))):
        use[func_of(i)][f"btn{w & 0xFFFF}"] += 1
for f in sorted(use):
    c = use[f]
    if c["+116 arr"] or c["+92 sw"]:
        print(f"func {f:08x}: {dict(c)}")
