"""Finds zero-filled runs in the executable that stay zero in live RAM snapshots and are never addressed by code."""
import re, struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
exe = disc.read(24, 919552)
code = exe[0x800:]                      # RAM 0x80010000 + offset
snaps = [open(p, "rb").read() for p in sys.argv[2:]]
runs = [(m.start(), m.end() - m.start()) for m in re.finditer(rb"\x00{256,}", code)]
print(f"{len(runs)} zero runs >= 256 bytes in the exe (offset, length):")
# addresses formed by code anywhere (exe + all overlays): collect lui/addiu(ori) constants in 0x80010000-0x800F0000
consts = set()
def scan(buf):
    n = len(buf) // 4
    W = struct.unpack("<%dI" % n, buf[:n * 4])
    for i, w in enumerate(W):
        if w >> 26 == 0x0F and (w & 0xFFFF) in range(0x8001, 0x800F):
            hi = (w & 0xFFFF) << 16
            for j in range(i + 1, min(i + 6, n)):
                x = W[j]
                if x >> 26 in (0x09, 0x0D, 0x23, 0x21, 0x25, 0x24, 0x2B, 0x29, 0x28, 0x20) and (x >> 21 & 31) == (w >> 16 & 31):
                    consts.add((hi + (sx(x & 0xFFFF) if x >> 26 != 0x0D else x & 0xFFFF)) & 0xFFFFFFFF)
scan(exe[0x800:])
for lba, size in ((556, 100168), (897, 99780), (802, 53644), (789, 25932), (605, 135352)):
    scan(disc.read(lba, size))
for off, ln in runs:
    ram = 0x80010000 + off
    live = all(s[ram - 0x80000000:ram - 0x80000000 + ln] == b"\x00" * ln for s in snaps) if snaps else None
    hit = [hex(c) for c in consts if ram - 0x40 <= c < ram + ln]
    print(f"  RAM {ram:#x}-{ram + ln:#x}  len {ln:5d}  zero in live snapshots: {live}  code constants inside: {hit[:4]}")
