"""Extracts the destination table (stage, alt, X, Z, c, d) from the reconstructed patch code. Data only."""
import struct, sys, collections, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

p = open(sys.argv[1], "rb").read()
pos, recs = 60, []
while pos < len(p):
    off = struct.unpack_from("<Q", p, pos)[0]
    n = p[pos + 8]
    recs.append((off, p[pos + 9:pos + 9 + n]))
    pos += 9 + n
ch = collections.defaultdict(dict)
for off, data in recs:
    for i, b in enumerate(data):
        if 24 <= off % 2352 + i < 24 + 2048 or True:
            o = off + i
            if 24 <= o % 2352 < 24 + 2048:
                ch[o // 2352][o % 2352 - 24] = b
big = bytearray(2048 * 2)
for j, lba in enumerate((322, 323)):
    for k, v in ch[lba].items():
        big[j * 2048 + k] = v
RAM0 = 0x80010000 + (322 - 25) * 2048
W = lambda a: struct.unpack_from("<I", big, a - RAM0)[0]

# dispatcher: "ori t0,zero,LOC ; beq v1,t0,CASE"
disp = {}
a = 0x800A4D54
while a < 0x800A5000:
    if W(a) >> 16 == 0x3408 and W(a + 4) >> 26 == 4:
        loc, w = W(a) & 0xFFFF, W(a + 4)
        disp[loc] = a + 8 + sx(w & 0xFFFF) * 4
        a += 12
    else:
        a += 4
def li(v):  # evaluate lui/ori/addiu pair or single ori
    return v
rows = []
for loc, case in sorted(disp.items()):
    regs = {}
    c = case
    while c < case + 0x40:
        w = W(c)
        op, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
        imm = w & 0xFFFF
        if op == 0x0D: regs[rt] = regs.get(rs, 0) | imm if rs else imm
        elif op == 0x0F: regs[rt] = imm << 16
        elif op == 0x09: regs[rt] = (regs.get(rs, 0) + sx(imm)) & 0xFFFFFFFF
        elif op == 4 and rs == 0 and rt == 0: break
        c += 4
    rows.append((loc, regs.get(8), regs.get(9), regs.get(10), regs.get(11), regs.get(12), regs.get(13)))
print(f"{len(rows)} locations")
print("loc  stage  alt    X          Z          c    d")
for loc, st, alt, x, z, cc, dd in rows:
    f = lambda v: "None    " if v is None else f"{v:#010x}"
    print(f"{loc:#04x}  {st:#05x}  {alt:#05x}  {f(x)}  {f(z)}  {cc:#04x} {dd:#04x}")
