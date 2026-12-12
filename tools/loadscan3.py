"""Finds exe code that reads two consecutive words (offset X and X+4) from one base and subtracts them.
That is how a loader would turn the LBA table into a sector count (next LBA - this LBA).  Read-only.
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
exe = disc.read(24, 919552)[0x800:]
EB = 0x80010000
n = len(exe) // 4
W = struct.unpack("<%dI" % n, exe[:n * 4])
found = []
for i in range(n - 8):
    a = W[i]
    if a >> 26 != 0x23: continue
    rs, rt, off = a >> 21 & 31, a >> 16 & 31, sx(a & 0xFFFF)
    for j in range(i + 1, min(i + 5, n)):
        b = W[j]
        if b >> 26 == 0x23 and (b >> 21 & 31) == rs and sx(b & 0xFFFF) in (off + 4, off - 4):
            for k in range(j + 1, min(j + 5, n)):
                c = W[k]
                if c >> 26 == 0 and c & 0x3F == 0x23:        # subu
                    found.append((EB + i * 4, off))
                    break
            break
print(len(found), "candidates:", [(hex(a), o) for a, o in found][:40])
