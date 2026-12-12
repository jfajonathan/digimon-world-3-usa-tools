"""Finds exe code that indexes the file-LBA table (0x800450C0..0x80045400) and prints it (read-only)."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
exe = disc.read(24, 919552)[0x800:]
BASE = 0x80010000
n = len(exe) // 4
W = struct.unpack("<%dI" % n, exe[:n * 4])
hits = []
for i, w in enumerate(W):
    if w >> 26 == 0x0F and (w & 0xFFFF) in (0x8004, 0x8005):
        reg = w >> 16 & 31
        for j in range(i + 1, min(i + 6, n)):
            x = W[j]
            if x >> 26 in (0x09, 0x23) and (x >> 21 & 31) == reg:
                a = ((w & 0xFFFF) << 16) + sx(x & 0xFFFF)
                if 0x800450C0 <= a < 0x80045420:
                    hits.append((BASE + i * 4, a))
print("code touching the LBA table:", [(hex(p), hex(a)) for p, a in hits])
for p, a in hits[:6]:
    print(f"==== around {p:#x} (table {a:#x})")
    for ad, w, t in disasm(exe, BASE, p - 0x40, p + 0xA0):
        print(f"{ad:08x} {w:08x} {t}")
