import struct, sys, collections
sys.path.insert(0, sys.argv[3])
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
        s, so = o // 2352, o % 2352
        if 24 <= so < 24 + 2048:
            ch[s][so - 24] = b

# timestamps: show a few of the 12-byte sectors to confirm they are only dates
for lba in (2299, 21367, 24808, 142734):
    d = ch[lba]
    print(lba, bytes(d[k] for k in sorted(d)).hex(), "at offsets", sorted(d)[:3])

def rebuild(lba, fill=0):
    b = bytearray([fill] * 2048)
    for k, v in ch[lba].items():
        b[k] = v
    return bytes(b)

# exe code cave: assume the original was zero-filled and look at what was written
EXE_BASE_LBA = 25      # lba 24 = exe header, code starts at lba 25 -> RAM 0x80010000
for lba in (322, 323):
    ram = 0x80010000 + (lba - EXE_BASE_LBA) * 2048
    buf = rebuild(lba)
    nz = [i for i, b in enumerate(buf) if b]
    print(f"== LBA {lba} -> RAM {ram:#x}: non-zero data from +{nz[0]:#x} to +{nz[-1]:#x}")
    if lba == 322:
        for a, w, t in disasm(buf, ram, ram + (nz[0] & ~3), ram + 0x800):
            print(f"{a:08x} {w:08x} {t}")
