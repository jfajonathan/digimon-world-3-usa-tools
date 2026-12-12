import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
BASE = 0x80082448
buf = disc.read(897, 99780)
n = len(buf) // 4
W = struct.unpack("<%dI" % n, buf[:n * 4])
def callers(target):
    return [BASE + i * 4 for i, w in enumerate(W) if w >> 26 == 3 and ((w & 0x3FFFFFF) << 2 | 0x80000000) == target]
for name, t in (("hit-test 80097644", 0x80097644), ("input 80097a68", 0x80097a68), ("draw 80097f2c", 0x80097f2c),
                ("cursor-move 800977f8", 0x800977f8)):
    cs = callers(t)
    print(name, "called from", [hex(c) for c in cs])
    for c in cs[:3]:
        print("   context:")
        for ad, w, tx in disasm(buf, BASE, c - 0x20, c + 0x0c):
            print(f"   {ad:08x} {w:08x} {tx}")
# jump tables / pointers to these functions (state handler tables)
for t in (0x80097644, 0x80097a68, 0x80097f2c):
    refs = [BASE + i * 4 for i, w in enumerate(W) if w == t]
    print(f"pointer words to {t:#x}:", [hex(r) for r in refs])
