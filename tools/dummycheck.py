"""Checks the DUMMY.;1 area of the image (free disc space) and the RAM right after the status overlay (read-only).

usage: python dummycheck.py image.bin [ram_snapshot ...]
"""
import struct, sys
path = sys.argv[1]
f = open(path, "rb")
LO, N = 257930, 17229                                  # DUMMY.;1 extent from the ISO directory (35,283,682 bytes)
def sector(l):
    f.seek(l * 2352); return f.read(2352)
for l in (LO, LO + 1, LO + 5000, LO + N - 1, LO + N, 24, 897, 945):
    s = sector(l)
    mm, ss, ff = s[12], s[13], s[14]
    print(f"LBA {l:6d}: sync {s[:12].hex()[:8]}.. header MSF {mm:02x}:{ss:02x}:{ff:02x} mode {s[15]}  subheader {s[16:24].hex()}  data zero: {s[24:2072] == bytes(2048)}")
nz = 0
for l in range(LO, LO + N):
    s = sector(l)
    if s[24:2072] != bytes(2048): nz += 1
print("DUMMY sectors with non-zero data:", nz, "of", N)
for p in sys.argv[2:]:
    ram = open(p, "rb").read()
    a, b = 0x8009AC48 - 0x80000000, 0x800A4CA4 - 0x80000000
    seg = ram[a:b]
    print(f"{p.split(chr(92))[-1]}: RAM 0x8009AC48..0x800A4CA4 ({b - a} bytes) all zero: {seg == bytes(len(seg))}; first non-zero offset:",
          next((i for i, v in enumerate(seg) if v), None))
