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
        o = off + i
        if 24 <= o % 2352 < 24 + 2048:
            ch[o // 2352][o % 2352 - 24] = b
big = bytearray(2048 * 2)
for j, lba in enumerate((322, 323)):
    for k, v in ch[lba].items():
        big[j * 2048 + k] = v
RAM0 = 0x80010000 + (322 - 25) * 2048
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
for a, w, t in disasm(bytes(big), RAM0, lo, hi):
    print(f"{a:08x} {w:08x} {t}")
