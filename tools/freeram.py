"""Finds blocks of the executable image that are zero in the file, zero in every RAM snapshot, and never addressed.

usage: python freeram.py image.bin snapshot1.bin [snapshot2.bin ...]
Only blocks that the overlays cannot overwrite (below 0x80082448) are reported.
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
snaps = [open(p, "rb").read() for p in sys.argv[2:]]
exe = disc.read(24, 919552)[0x800:]
LO, HI = 0x80010000, 0x80082448
files = {"exe": (exe, 0x80010000)}
for n, (lba, size) in {"FIELDSTG": (556, 100168), "STSTATUS": (897, 99780), "STGDGLAB": (802, 53644), "STFGTREP": (789, 25932),
                       "FIGHTSTG": (605, 135352), "STITSHOP": (862, 41916), "STGTRAIN": (841, 41928), "CARDGAME": (483, 141404),
                       "CNTY_SEL": (553, 5956), "STAGSLCT": (709, 19188), "STPLNMET": (883, 27708), "SDIGIEDT": (672, 13580),
                       "STCRDSHP": (743, 41220), "STCRDDEK": (725, 35020), "STDGNAME": (764, 24384), "STDWTITL": (776, 25364),
                       "STGMCARD": (829, 23356), "WFIGHTMN": (946, 20600), "WFIGHTTS": (957, 14588)}.items():
    files[n] = (disc.read(lba, size), 0x80082448)
touched = []                                         # every address a lui(+imm)/word could point to
for name, (buf, base) in files.items():
    n = len(buf) // 4
    W = struct.unpack("<%dI" % n, buf[:n * 4])
    for i, w in enumerate(W):
        if LO <= w < HI: touched.append(w)
        if w >> 26 == 0x0F and (w & 0xFFFF) in range(0x8001, 0x800A):
            hi = (w & 0xFFFF) << 16
            for j in range(i + 1, min(i + 8, n)):
                x = W[j]
                if x >> 26 in (0x09, 0x0D, 0x23, 0x21, 0x25, 0x24, 0x20, 0x2B, 0x29, 0x28) and (x >> 21 & 31) == (w >> 16 & 31):
                    v = (hi + (sx(x & 0xFFFF) if x >> 26 != 0x0D else x & 0xFFFF)) & 0xFFFFFFFF
                    if LO <= v < HI: touched.append(v)
touched.sort()
import bisect
BLOCK = 0x100
free = []
for a in range(LO, HI, BLOCK):
    o = a - LO
    if exe[o:o + BLOCK] != b"\0" * BLOCK: continue
    if any(s[a - 0x80000000:a - 0x80000000 + BLOCK] != b"\0" * BLOCK for s in snaps): continue
    j = bisect.bisect_left(touched, a - 0x20)
    if j < len(touched) and touched[j] < a + BLOCK: continue
    free.append(a)
runs, start = [], None
for a in free:
    if start is None: start = prev = a
    elif a == prev + BLOCK: prev = a
    else: runs.append((start, prev + BLOCK)); start = prev = a
if start is not None: runs.append((start, prev + BLOCK))
print("free runs (start, end, bytes):")
for s, e in runs:
    print(f"   {s:08x}-{e:08x}  {e - s:7d}")
