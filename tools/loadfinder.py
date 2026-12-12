"""Looks for the function that loads a file by id: code that indexes a table near 0x80045xxx and calls the CD read."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
exe = disc.read(24, 919552)[0x800:]
EB = 0x80010000
n = len(exe) // 4
W = struct.unpack("<%dI" % n, exe[:n * 4])
LO, HI = 0x80044000, 0x80045500
print("pointer words into the LBA table area:", [(hex(EB + i * 4), hex(w)) for i, w in enumerate(W) if LO <= w < HI and w & 3 == 0][:20])
hits = []
for i, w in enumerate(W):
    if w >> 26 == 0x0F and (w & 0xFFFF) in (0x8004, 0x8005):
        for j in range(i + 1, min(i + 6, n)):
            x = W[j]
            if x >> 26 in (0x09, 0x0D, 0x23) and (x >> 21 & 31) == (w >> 16 & 31):
                v = ((w & 0xFFFF) << 16) + (sx(x & 0xFFFF) if x >> 26 != 0x0D else x & 0xFFFF)
                if LO <= v & 0xFFFFFFFF < HI: hits.append((EB + j * 4, v & 0xFFFFFFFF))
print("lui+imm references:", [(hex(a), hex(v)) for a, v in hits][:20])
# the neighbours of the table start: print words before 0x800450c0 to find where the LBA list begins
base = 0x800450C0
print("words before the table:", [(hex(base - 4 * k), W[(base - 4 * k - EB) // 4]) for k in range(1, 9)][::-1])
# exe words equal to small LBAs used by loaders: 'li a0,897'? search immediates 0x381 (897) and 49
for val, nm in ((0x381, "897"), (0x31, "49")):
    r = [hex(EB + i * 4) for i, w in enumerate(W) if (w >> 16 in (0x2404, 0x2405, 0x2406, 0x3404, 0x3405) ) and (w & 0xFFFF) == val]
    print(nm, "immediates:", r[:6])
