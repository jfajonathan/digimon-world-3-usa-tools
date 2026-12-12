"""Lists absolute global addresses (0x8004xxxx/0x8005xxxx) touched by an overlay, with op and count."""
import struct, sys, os, collections
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
name = sys.argv[2]
lba, size = {"STAGSLCT": (709, 19188), "CNTY_SEL": (553, 5956), "STPLNMET": (883, 27708), "FIELDSTG": (556, 100168)}[name]
buf = disc.read(lba, size)
n = len(buf) // 4
W = struct.unpack("<%dI" % n, buf[:n * 4])
MEM = {0x20: "lb", 0x21: "lh", 0x23: "lw", 0x24: "lbu", 0x25: "lhu", 0x28: "sb", 0x29: "sh", 0x2B: "sw"}
cnt = collections.defaultdict(collections.Counter)
for i, w in enumerate(W):
    if w >> 26 != 0x0F or (w & 0xFFFF) not in (0x8004, 0x8005):
        continue
    known = {w >> 16 & 31: (w & 0xFFFF) << 16}
    for j in range(i + 1, min(i + 12, n)):
        x = W[j]
        op, rs, rt = x >> 26, x >> 21 & 31, x >> 16 & 31
        simm = sx(x & 0xFFFF)
        if rs in known:
            if op == 0x09:
                known[rt] = known[rs] + simm
                continue
            if op in MEM:
                cnt[(known[rs] + simm) & 0xFFFFFFFF][MEM[op]] += 1
        if op in (0x09, 0x23, 0x0F, 0x0D) and rt in known:
            known.pop(rt, None)
rows = sorted(cnt.items())
print(name, "distinct globals:", len(rows))
for a, c in rows:
    if 0x80042000 <= a <= 0x8004C000:
        print(f"  {a:08x}  {dict(c)}")
