"""Inspects a RAM range of the executable: content pattern, references from code/data, and stability in RAM snapshots.

usage: python fillcheck.py image.bin 800a4800 800a5800 snapshot...
"""
import collections, re, struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
LO, HI = int(sys.argv[2], 16), int(sys.argv[3], 16)
snaps = [open(p, "rb").read() for p in sys.argv[4:]]
exe = disc.read(24, 919552)[0x800:]
seg = exe[LO - 0x80010000:HI - 0x80010000]
print(f"range {LO:#x}-{HI:#x} ({HI - LO} bytes)")
words = struct.unpack("<%dH" % (len(seg) // 2), seg)
cnt = collections.Counter(words)
print("most common halfwords:", [(f"{k:04x}", v) for k, v in cnt.most_common(6)], "| distinct:", len(cnt))
runs = [(m.start(), m.end() - m.start()) for m in re.finditer(rb"(..)\1{15,}", seg, re.S)]
print("long repeated runs (offset, bytes):", runs[:10])
stable = all(s[LO - 0x80000000:HI - 0x80000000] == seg for s in snaps)
print("identical to the file in every snapshot:", stable, f"({len(snaps)} snapshots)")
files = {"exe": (exe, 0x80010000)}
for n, (lba, size) in {"FIELDSTG": (556, 100168), "STSTATUS": (897, 99780), "STGDGLAB": (802, 53644), "STFGTREP": (789, 25932),
                       "FIGHTSTG": (605, 135352), "STITSHOP": (862, 41916), "STGTRAIN": (841, 41928), "CARDGAME": (483, 141404),
                       "CNTY_SEL": (553, 5956), "STAGSLCT": (709, 19188), "STPLNMET": (883, 27708), "WFIGHTMN": (946, 20600),
                       "WFIGHTTS": (957, 14588), "STDGNAME": (764, 24384), "STDWTITL": (776, 25364), "STGMCARD": (829, 23356),
                       "STCRDSHP": (743, 41220), "STCRDDEK": (725, 35020)}.items():
    files[n] = (disc.read(lba, size), 0x80082448)
refs = []
for name, (buf, base) in files.items():
    n = len(buf) // 4
    W = struct.unpack("<%dI" % n, buf[:n * 4])
    for i, w in enumerate(W):
        pc = base + i * 4
        if LO <= w < HI: refs.append((name, pc, "word", w))
        op = w >> 26
        if op in (2, 3):
            t = (pc & 0xF0000000) | (w & 0x3FFFFFF) << 2
            if LO <= t < HI and not (LO <= pc < HI): refs.append((name, pc, "jump", t))
        if op == 0x0F and (w & 0xFFFF) in (0x800A, 0x8009, 0x800B):
            for j in range(i + 1, min(i + 8, n)):
                x = W[j]
                if x >> 26 in (0x09, 0x0D, 0x23, 0x21, 0x25, 0x24, 0x20, 0x2B, 0x29, 0x28) and (x >> 21 & 31) == (w >> 16 & 31):
                    v = (((w & 0xFFFF) << 16) + (sx(x & 0xFFFF) if x >> 26 != 0x0D else x & 0xFFFF)) & 0xFFFFFFFF
                    if LO - 0x40 <= v < HI: refs.append((name, base + j * 4, "lui+imm", v))
print("references:", [(n, hex(p), k, hex(t)) for n, p, k, t in refs][:12], f"({len(refs)} total)")
