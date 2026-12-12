"""Finds code that builds the overlay load address 0x80082448 (the destination of every overlay read)."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
files = {"exe": (disc.read(24, 919552)[0x800:], 0x80010000)}
for n, (lba, size) in {"FIELDSTG": (556, 100168), "STSTATUS": (897, 99780), "STGDGLAB": (802, 53644)}.items():
    files[n] = (disc.read(lba, size), 0x80082448)
T = 0x80082448
for name, (buf, base) in files.items():
    n = len(buf) // 4
    W = struct.unpack("<%dI" % n, buf[:n * 4])
    for i, w in enumerate(W):
        if w >> 26 == 0x0F and (w & 0xFFFF) == 0x8008:
            for j in range(i + 1, min(i + 6, n)):
                x = W[j]
                if x >> 26 in (0x09, 0x0D) and (x >> 21 & 31) == (w >> 16 & 31):
                    v = 0x80080000 + (sx(x & 0xFFFF) if x >> 26 == 9 else x & 0xFFFF)
                    if v & 0xFFFFFFFF == T:
                        print(f"{name}: constant 0x80082448 built at {base + j * 4:#x}")
                        for ad, ww, tt in disasm(buf, base, base + i * 4 - 0x30, base + j * 4 + 0x40):
                            print(f"   {ad:08x} {ww:08x} {tt}")
                        break
