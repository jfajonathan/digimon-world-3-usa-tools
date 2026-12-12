"""UNRELIABLE - kept as a warning. Finds functions that look unreferenced (jal / pointer word / lui+addiu|ori).

It reported 0x80024694 as dead, but that address is the middle of a function: the compiler put two instructions
before the "addiu sp" prologue, so the real entry (0x8002468C) is referenced from a table. Overwriting it froze the
game at boot. Never choose space from this output; see exegaps.py and docs/NOTES.md.


A function = from an 'addiu sp,sp,-N' prologue up to the next one. Candidates must be large to be useful.
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
exe = disc.read(24, 919552)[0x800:]
EB = 0x80010000
files = {"exe": (exe, EB)}
for n, (lba, size) in {"FIELDSTG": (556, 100168), "STSTATUS": (897, 99780), "STGDGLAB": (802, 53644), "STFGTREP": (789, 25932),
                       "FIGHTSTG": (605, 135352), "STITSHOP": (862, 41916), "STGTRAIN": (841, 41928), "CARDGAME": (483, 141404),
                       "CNTY_SEL": (553, 5956), "STAGSLCT": (709, 19188), "STPLNMET": (883, 27708), "SDIGIEDT": (672, 13580),
                       "STCRDSHP": (743, 41220), "STCRDDEK": (725, 35020), "STDGNAME": (764, 24384), "STDWTITL": (776, 25364),
                       "STGMCARD": (829, 23356), "WFIGHTMN": (946, 20600), "WFIGHTTS": (957, 14588), "SHOCKTST": (682, 7748),
                       "SOUNDTST": (703, 11672), "STFGTREP2": (789, 25932), "SFSTDATA": (679, 5016), "SMDLDATA": (686, 33980),
                       "STCRDABM": (719, 11600), "STPLNMET2": (883, 27708)}.items():
    files[n] = (disc.read(lba, size), 0x80082448)
refs = set()
for name, (buf, base) in files.items():
    n = len(buf) // 4
    W = struct.unpack("<%dI" % n, buf[:n * 4])
    for i, w in enumerate(W):
        if w >> 26 == 3: refs.add((w & 0x3FFFFFF) << 2 | 0x80000000)
        if 0x80010000 <= w < 0x800F0000 and w & 3 == 0: refs.add(w)
        if w >> 26 == 0x0F:
            hi = (w & 0xFFFF) << 16
            for j in range(i + 1, min(i + 8, n)):
                x = W[j]
                if x >> 26 in (0x09, 0x0D) and (x >> 21 & 31) == (w >> 16 & 31):
                    refs.add((hi + (sx(x & 0xFFFF) if x >> 26 == 9 else x & 0xFFFF)) & 0xFFFFFFFF)
n = len(exe) // 4
W = struct.unpack("<%dI" % n, exe[:n * 4])
starts = [i for i, w in enumerate(W) if w >> 16 == 0x27BD and w & 0x8000]
ends = starts[1:] + [n]
rows = []
for s, e in zip(starts, ends):
    a = EB + s * 4
    if a not in refs and (e - s) * 4 >= 200:
        rows.append(((e - s) * 4, a))
rows.sort(reverse=True)
print(f"{len(starts)} functions; unreferenced and >= 200 bytes: {len(rows)}")
for ln, a in rows[:25]:
    first = [dis(W[(a - EB) // 4 + k], 0) for k in range(4)]
    print(f"   {a:08x}  {ln:5d} bytes  {first}")
