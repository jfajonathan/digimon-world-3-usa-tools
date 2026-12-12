"""Compares two RAM snapshots; lists changed halfwords in the game's global data area."""
import struct, sys
a, b = open(sys.argv[1], "rb").read(), open(sys.argv[2], "rb").read()
lo, hi = int(sys.argv[3], 16) - 0x80000000, int(sys.argv[4], 16) - 0x80000000
rows = []
for o in range(lo, hi, 2):
    x, y = struct.unpack_from("<H", a, o)[0], struct.unpack_from("<H", b, o)[0]
    if x != y:
        rows.append((0x80000000 + o, x, y))
print(len(rows), "changed halfwords in", sys.argv[3], "-", sys.argv[4])
for addr, x, y in rows[:int(sys.argv[5]) if len(sys.argv) > 5 else 120]:
    print(f"  {addr:08x}: {x:5d} ({x:#06x}) -> {y:5d} ({y:#06x})")
