"""Does anything in the exe or any overlay reference the given addresses? (words, jal, lui+addiu/ori) - read-only."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
targets = [int(x, 16) for x in sys.argv[2:]]
files = {"exe": (disc.read(24, 919552)[0x800:], 0x80010000)}
for n, (lba, size) in {"FIELDSTG": (556, 100168), "STSTATUS": (897, 99780), "STGDGLAB": (802, 53644), "STFGTREP": (789, 25932),
                       "FIGHTSTG": (605, 135352), "STITSHOP": (862, 41916), "STGTRAIN": (841, 41928), "CARDGAME": (483, 141404),
                       "CNTY_SEL": (553, 5956), "STAGSLCT": (709, 19188), "STPLNMET": (883, 27708)}.items():
    files[n] = (disc.read(lba, size), 0x80082448)
for t in targets:
    found = []
    for name, (buf, base) in files.items():
        n = len(buf) // 4
        W = struct.unpack("<%dI" % n, buf[:n * 4])
        for i, w in enumerate(W):
            hit = False
            if w == t or (w >> 26 == 3 and ((w & 0x3FFFFFF) << 2 | 0x80000000) == t):
                hit = True
            elif w >> 26 == 0x0F and (w & 0xFFFF) == (t >> 16) + (1 if t & 0x8000 else 0):
                for j in range(i + 1, min(i + 8, n)):
                    x = W[j]
                    if x >> 26 in (0x09, 0x0D) and (x >> 21 & 31) == (w >> 16 & 31):
                        v = ((w & 0xFFFF) << 16) + (sx(x & 0xFFFF) if x >> 26 == 9 else x & 0xFFFF)
                        if v & 0xFFFFFFFF == t: hit = True
            if hit: found.append((name, hex(base + i * 4)))
    print(f"{t:#x}: referenced from {found if found else 'nowhere'}")
