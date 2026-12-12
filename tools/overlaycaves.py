"""Zero-filled runs inside an overlay and whether any code or pointer refers to them (read-only)."""
import re, struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
name = sys.argv[2] if len(sys.argv) > 2 else "STSTATUS"
lba, size = FILES[name]
buf = disc.read(lba, size)
BASE = 0x80082448
n = len(buf) // 4
W = struct.unpack("<%dI" % n, buf[:n * 4])
refs = set()
for i, w in enumerate(W):
    if w >> 26 == 0x0F and (w & 0xFFFF) in range(0x8008, 0x800B):
        hi = (w & 0xFFFF) << 16
        for j in range(i + 1, min(i + 8, n)):
            x = W[j]
            if x >> 26 in (0x09, 0x0D) and (x >> 21 & 31) == (w >> 16 & 31):
                refs.add((hi + (sx(x & 0xFFFF) if x >> 26 == 9 else x & 0xFFFF)) & 0xFFFFFFFF)
for w in W:                                  # pointer words (tables of addresses)
    if 0x80082448 <= w < 0x8009B000:
        refs.add(w)
print(f"{name}: {len(refs)} distinct internal addresses referenced")
for m in re.finditer(rb"\x00{128,}", buf):
    a, b = BASE + m.start(), BASE + m.end()
    inside = sorted(r for r in refs if a - 4 <= r < b)
    after = [r for r in sorted(refs) if r >= b][:1]
    print(f"zero run {a:#x}-{b:#x} ({b - a} bytes) file offset {m.start():#x}; referenced inside: {[hex(r) for r in inside[:6]]}; next ref after: {[hex(r) for r in after]}")
