"""Dumps the per-rookie digivolution records from a RAM snapshot (read-only analysis).

usage: python evodata.py ram_snapshot.bin
Rookie blocks are 988 bytes apart starting at 0x80048C48; records of 20 bytes start at +0x58 (id halfword,
skill exp word at +4), per the DuckStation cheat database.
"""
import struct, sys
ram = open(sys.argv[1], "rb").read()
names = ["Kotemon", "Kumamon", "Monmon", "Agumon", "Veemon", "Guilmon", "Renamon", "Patamon"]
BASE, STRIDE = 0x80048C48, 988
for k, n in enumerate(names):
    b = BASE + k * STRIDE - 0x80000000
    head = struct.unpack_from("<12H", ram, b)
    print(f"== {n} @ {BASE + k * STRIDE:#x}  first halfwords: {[f'{x:04x}' for x in head]}")
    recs = []
    for r in range(44):
        o = b + 0x58 + r * 20
        rec = ram[o:o + 20]
        if len(rec) < 20: break
        recs.append(rec)
    for r, rec in enumerate(recs[:14]):
        w = struct.unpack("<HHI3I", rec[:20])
        print(f"   rec {r:2d} @ {BASE + k * STRIDE + 0x58 + r * 20:#x}: " + rec.hex(" "))
