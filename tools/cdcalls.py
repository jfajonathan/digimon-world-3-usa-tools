"""Looks for CD read call sites: 'li aN,0x80' (double-speed mode) next to a jal, and CdIntToPos-like conversions (read-only)."""
import struct, sys, os, collections
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
exe = disc.read(24, 919552)[0x800:]
EB = 0x80010000
n = len(exe) // 4
W = struct.unpack("<%dI" % n, exe[:n * 4])
def fn_of(i):
    best = max((k for k in range(i, max(i - 400, 0), -1) if W[k] >> 16 == 0x27BD and W[k] & 0x8000), default=None)
    return EB + best * 4 if best is not None else None
print("sites with 'li a2,0x80':")
for i, w in enumerate(W):
    if w == 0x24060080:
        calls = [(EB + j * 4, hex(((W[j] & 0x3FFFFFF) << 2) | 0x80000000)) for j in range(i - 6, i + 6) if 0 <= j < n and W[j] >> 26 == 3]
        print(f"   {EB + i * 4:08x} in fn {fn_of(i):#x}  calls near: {calls}")
cnt = collections.Counter()
for w in W:
    if w >> 26 == 3: cnt[((w & 0x3FFFFFF) << 2) | 0x80000000] += 1
print("most called exe functions in the 0x8001a000..0x8001e000 range:", [(hex(a), c) for a, c in cnt.most_common(400) if 0x8001a000 <= a < 0x8001e000][:10])
