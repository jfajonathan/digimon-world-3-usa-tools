"""Finds large stretches of the executable's code that nothing can enter (read-only).

A "gap" is a range between two entry points (addresses referenced by a jal, a pointer word, or a lui+addiu/ori
anywhere in the exe or any overlay) whose first instruction is not a continuation of the previous code. For each
gap the report shows the entry that precedes it and how many bytes follow before the next entry. Reference to ANY
address in the range is also searched across the whole disc, so data files holding pointers are covered.
"""
import re, struct, sys, os, bisect
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

path = sys.argv[1]
disc = Disc(path)
exe = disc.read(24, 919552)[0x800:]
EB = 0x80010000
files = {"exe": (exe, EB)}
for n, (lba, size) in {"FIELDSTG": (556, 100168), "STSTATUS": (897, 99780), "STGDGLAB": (802, 53644), "STFGTREP": (789, 25932),
                       "FIGHTSTG": (605, 135352), "STITSHOP": (862, 41916), "STGTRAIN": (841, 41928), "CARDGAME": (483, 141404),
                       "CNTY_SEL": (553, 5956), "STAGSLCT": (709, 19188), "STPLNMET": (883, 27708), "SDIGIEDT": (672, 13580),
                       "STCRDSHP": (743, 41220), "STCRDDEK": (725, 35020), "STDGNAME": (764, 24384), "STDWTITL": (776, 25364),
                       "STGMCARD": (829, 23356), "WFIGHTMN": (946, 20600), "WFIGHTTS": (957, 14588), "SHOCKTST": (682, 7748),
                       "SOUNDTST": (703, 11672), "SFSTDATA": (679, 5016), "SMDLDATA": (686, 33980), "STCRDABM": (719, 11600)}.items():
    files[n] = (disc.read(lba, size), 0x80082448)
entries = set()
for name, (buf, base) in files.items():
    n = len(buf) // 4
    W = struct.unpack("<%dI" % n, buf[:n * 4])
    for i, w in enumerate(W):
        if w >> 26 == 3: entries.add((w & 0x3FFFFFF) << 2 | 0x80000000)
        if 0x80010000 <= w < 0x800F0000 and w & 3 == 0: entries.add(w)
        if w >> 26 == 0x0F and (w & 0xFFFF) in range(0x8001, 0x800F):
            hi = (w & 0xFFFF) << 16
            for j in range(i + 1, min(i + 8, n)):
                x = W[j]
                if x >> 26 in (0x09, 0x0D) and (x >> 21 & 31) == (w >> 16 & 31):
                    v = (hi + (sx(x & 0xFFFF) if x >> 26 == 9 else x & 0xFFFF)) & 0xFFFFFFFF
                    if 0x80010000 <= v < 0x800F0000: entries.add(v)
ents = sorted(e for e in entries if 0x80010000 <= e < 0x800A4000)           # code part of the exe
# raw image data, for pointers stored in data files
data = open(path, "rb").read()
user = b"".join(data[i + 24:i + 2072] for i in range(0, len(data), 2352))
W = struct.unpack("<%dI" % (len(exe) // 4), exe[:len(exe) // 4 * 4])
rows = []
for a, b in zip(ents, ents[1:]):
    if b - a < 1400: continue
    # skip the body of the function that starts at a: up to its last "jr ra" before b (+ delay slot)
    last = None
    for k in range((a - EB) // 4, (b - EB) // 4):
        if W[k] == 0x03E00008: last = k
    if last is None: continue
    start = EB + (last + 2) * 4                                  # first byte after the final jr ra + delay slot
    free = b - start
    if free < 700: continue
    rows.append((start, b, free, a))
print("candidate gaps (start, next entry, bytes, previous entry):")
good = []
for start, b, free, a in rows:
    inner = [e for e in entries if start - 16 <= e < b]
    if inner: continue
    # pointer words to any 4-aligned address in the range anywhere on the disc
    hit = False
    for t in range(start & ~3, b, 4):
        pat = struct.pack("<I", t)
        if user.find(pat) >= 0: hit = True; break
    if hit: continue
    good.append((start, b, free, a))
    print(f"   {start:08x}-{b:08x}  {free:5d} bytes   (previous entry {a:08x})")
print(len(good), "clean gaps")
