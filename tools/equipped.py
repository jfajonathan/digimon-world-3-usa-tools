"""Shows the 3 equipped digivolution values of each rookie and the matching learned records (read-only).

usage: python equipped.py ram_snapshot.bin
Layout (from the Lab/exe code): rookie block = 0x80048C48 + 988*k; +0x50 = 3 halfwords equipped; +0x58 = 44 records of
20 bytes; record +0 halfword is the value stored in the equipped list.
"""
import struct, sys
ram = open(sys.argv[1], "rb").read()
names = ["Kotemon", "Kumamon", "Monmon", "Agumon", "Veemon", "Guilmon", "Renamon", "Patamon"]
for k, n in enumerate(names):
    b = 0x80048C48 + 988 * k - 0x80000000
    eq = struct.unpack_from("<3h", ram, b + 0x50)
    recs = [struct.unpack_from("<hhI", ram, b + 0x58 + 20 * i) for i in range(44)]
    learned = [(i, r[0], r[1], r[2]) for i, r in enumerate(recs) if r[0] >= 3]
    print(f"{n}: equipped values {list(eq)}; learned records {len(learned)}")
    if k == 0 or learned:
        for i, v, w, e in learned[:44]:
            mark = " <== equipped" if v in eq else ""
            print(f"    rec {i:2d}: value {v:#06x} ({v:4d})  second {w:3d}  exp {e:6d}{mark}")
