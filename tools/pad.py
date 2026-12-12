import sys, collections
sys.path.insert(0, sys.argv[2])
from mips import *

BASE = 0x80082448
d = Disc(sys.argv[1])
buf = d.read(*FILES["STSTATUS"])
n = len(buf) // 4
W = struct.unpack("<%dI" % n, buf[:n * 4])
PAD = {0x0001: "L2", 0x0002: "R2", 0x0004: "L1", 0x0008: "R1", 0x0010: "TRI", 0x0020: "CIR", 0x0040: "CROSS",
       0x0080: "SQR", 0x0100: "SELECT", 0x0800: "START", 0x1000: "UP", 0x2000: "RIGHT", 0x4000: "DOWN", 0x8000: "LEFT"}
cnt = collections.Counter()
rows = []
for i, w in enumerate(W):
    if w >> 26 == 0x0C and (w & 0xFFFF) in PAD:
        cnt[PAD[w & 0xFFFF]] += 1
        rows.append(i)
print("andi with pad masks:", dict(cnt))
# functions = every addiu sp,sp,-N
starts = [i for i, w in enumerate(W) if w >> 16 == 0x27BD and w & 0x8000]
def func_of(i):
    best = max((s for s in starts if s <= i), default=0)
    return BASE + best * 4
byf = collections.defaultdict(list)
for i in rows:
    byf[func_of(i)].append(PAD[W[i] & 0xFFFF])
for f, masks in sorted(byf.items()):
    print(f"  func {f:08x}: {masks}")
print("functions in file:", len(starts))
# show first function with many pad tests, with context
top = max(byf, key=lambda f: len(byf[f]))
print("---- disassembly of the busiest function (first 90 insns) at", hex(top))
for a, w, t in list(disasm(buf, BASE, top, top + 90 * 4)):
    print(f"{a:08x} {w:08x} {t}")
