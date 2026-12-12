"""Looks for the table of sector counts that parallels the LBA table in the executable (read-only).

The LBA table has, in order: ... 841 (STGTRAIN), 862 (STITSHOP), 883 (STPLNMET), 897 (STSTATUS), 946 (WFIGHTMN) ...
Their sector counts are 21, 21, 14, 49, 11 (from the file sizes). Search 8/16/32-bit arrays for that run.
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
exe = disc.read(24, 919552)[0x800:]
EB = 0x80010000
run = [21, 21, 14, 49, 11]
for fmt, size, name in (("<B", 1, "u8"), ("<H", 2, "u16"), ("<I", 4, "u32")):
    pat = b"".join(struct.pack(fmt, v) for v in run)
    i, hits = 0, []
    while True:
        i = exe.find(pat, i)
        if i < 0: break
        hits.append(EB + i)
        i += 1
    print(name, "run found at", [hex(h) for h in hits])
    for h in hits[:2]:
        o = h - EB
        print("   neighbours:", [struct.unpack_from(fmt, exe, o + size * k)[0] for k in range(-4, 12)])
# index of STSTATUS in the LBA table, for reference
W = struct.unpack("<%dI" % (len(exe) // 4), exe[:len(exe) // 4 * 4])
i = W.index(897)
print("LBA table: 897 is at", hex(EB + i * 4), "; neighbours:", W[i - 4:i + 5])
