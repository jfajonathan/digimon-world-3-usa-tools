"""Dumps DIGIMON_DATA (55 entries at 0x8003EB68 in the USA executable, name/address from ReGame-Labs/dw3_decomp) - read-only.

usage: python digimondata.py image.bin [--raw]
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import Disc

TABLE, COUNT = 0x8003EB68, 55
exe = Disc(sys.argv[1]).read(24, 919552)[0x800:]
off = TABLE - 0x80010000


def stride():
    """Entry size: the smallest even step for which all 55 entries start with a distinct, plausible id."""
    for s in range(0x58, 0x400, 2):
        ids = [struct.unpack_from("<H", exe, off + s * i)[0] for i in range(COUNT)]
        if len(set(ids)) == COUNT and all(1 <= x < 1000 for x in ids):
            yield s


if __name__ == "__main__":
    cands = list(stride())
    print("candidate entry sizes:", [hex(c) for c in cands[:6]])
    s = cands[0]
    if "--raw" in sys.argv:
        for i in (0, 1, 8, 9):
            e = exe[off + s * i: off + s * i + s]
            print(f"entry {i}:", " ".join(f"{v:04x}" for v in struct.unpack(f"<{s // 2}H", e)))
    print("idx   id  | battle stats (str def spi wis spd cha)      | resistances (7)                 | status resists")
    for i in range(COUNT):
        b = off + s * i
        did = struct.unpack_from("<H", exe, b)[0]
        bs = struct.unpack_from("<6h", exe, b + 2)
        rs = struct.unpack_from("<7h", exe, b + 0x0E)
        st = struct.unpack_from("<5b", exe, b + 0x2C)
        print(f"{i:3d} {did:4d}  | {' '.join(f'{v:5d}' for v in bs)} | {' '.join(f'{v:4d}' for v in rs)} | {' '.join(f'{v:4d}' for v in st)}")
