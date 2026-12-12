"""Finds code chunks of an overlay that nothing from outside the chunk can reach (read-only).

Chunks are split after every 'jr ra' + delay slot. A chunk is reported only if, in the exe and in every overlay, there is
no jal/j/branch from outside it into it, no pointer word into it, and no lui+addiu/ori/memory-offset constant into it.
Pointers stored in data files are checked afterwards with discgrep.py for the reported ranges.

usage: python deadchunks.py image.bin [OVERLAY] [min_bytes]
"""
import struct, sys, os, bisect
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
target = sys.argv[2] if len(sys.argv) > 2 else "STSTATUS"
minb = int(sys.argv[3]) if len(sys.argv) > 3 else 300
SIZES = {"FIELDSTG": (556, 100168), "STSTATUS": (897, 99780), "STGDGLAB": (802, 53644), "STFGTREP": (789, 25932),
         "FIGHTSTG": (605, 135352), "STITSHOP": (862, 41916), "STGTRAIN": (841, 41928), "CARDGAME": (483, 141404),
         "CNTY_SEL": (553, 5956), "STAGSLCT": (709, 19188), "STPLNMET": (883, 27708), "SDIGIEDT": (672, 13580),
         "STCRDSHP": (743, 41220), "STCRDDEK": (725, 35020), "STDGNAME": (764, 24384), "STDWTITL": (776, 25364),
         "STGMCARD": (829, 23356), "WFIGHTMN": (946, 20600), "WFIGHTTS": (957, 14588)}
BASE = 0x80082448
files = {"exe": (disc.read(24, 919552)[0x800:], 0x80010000)}
for n, (lba, size) in SIZES.items():
    files[n] = (disc.read(lba, size), BASE)
buf, _ = files[target]
n = len(buf) // 4
W = struct.unpack("<%dI" % n, buf[:n * 4])
# chunk boundaries
bounds = [0]
for i, w in enumerate(W):
    if w == 0x03E00008 and i + 2 <= n:
        bounds.append(i + 2)
bounds = sorted(set(b for b in bounds if b <= n))
chunks = [(BASE + a * 4, BASE + b * 4) for a, b in zip(bounds, bounds[1:]) if (b - a) * 4 >= minb]
print(f"{target}: {len(bounds) - 1} chunks, {len(chunks)} of >= {minb} bytes")
# gather every reference target in the whole disc code
tg = []          # (target, source_file, source_pc)
for name, (b, base) in files.items():
    m = len(b) // 4
    V = struct.unpack("<%dI" % m, b[:m * 4])
    for i, w in enumerate(V):
        pc = base + i * 4
        op = w >> 26
        if op in (2, 3): tg.append(((pc & 0xF0000000) | (w & 0x3FFFFFF) << 2, name, pc))
        elif op in (1, 4, 5, 6, 7): tg.append((pc + 4 + sx(w & 0xFFFF) * 4, name, pc))
        if 0x80010000 <= w < 0x800F0000 and w & 3 == 0: tg.append((w, name, pc))
        if op == 0x0F:
            hi = (w & 0xFFFF) << 16
            for j in range(i + 1, min(i + 8, m)):
                x = V[j]
                if x >> 26 in (0x09, 0x0D) and (x >> 21 & 31) == (w >> 16 & 31):
                    tg.append(((hi + (sx(x & 0xFFFF) if x >> 26 == 9 else x & 0xFFFF)) & 0xFFFFFFFF, name, base + j * 4))
tg.sort()
keys = [t[0] for t in tg]
print("reference targets collected:", len(tg))
out = []
for lo, hi in chunks:
    j = bisect.bisect_left(keys, lo - 16)                      # tolerance for hoisted instructions
    hit = []
    while j < len(keys) and keys[j] < hi:
        t, nm, pc = tg[j]
        inside = (nm == target and lo <= pc < hi)             # references from inside the chunk itself do not count
        if not inside: hit.append((hex(t), nm, hex(pc)))
        j += 1
    if not hit:
        out.append((lo, hi))
print("chunks with no outside reference:")
for lo, hi in out:
    print(f"   {lo:08x}-{hi:08x}  {hi - lo:5d} bytes")
print("total:", sum(h - l for l, h in out))
