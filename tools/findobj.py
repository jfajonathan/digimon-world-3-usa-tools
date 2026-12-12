"""Finds the status-page object holding a working copy of the equipped digivolution values (read-only).

usage: python findobj.py ram_snapshot.bin v1 v2 v3
Looks for the three halfwords in sequence (the page keeps them at object+116) and prints neighbouring fields.
"""
import struct, sys
ram = open(sys.argv[1], "rb").read()
vals = [int(x, 0) for x in sys.argv[2:5]]
pat = struct.pack("<3H", *vals)
i = 0
while True:
    i = ram.find(pat, i)
    if i < 0: break
    addr = 0x80000000 + i
    obj = addr - 116
    print(f"match at {addr:#x} -> object candidate {obj:#x}")
    o = obj - 0x80000000
    f = lambda off: struct.unpack_from("<i", ram, o + off)[0]
    print("   +12 =", f(12), " +16 =", f(16), " +20 =", f(20), " +88 =", f(88), " +92 =", f(92), " +108 =", f(108), " +112 =", f(112))
    print("   halfwords +116..+136:", struct.unpack_from("<10h", ram, o + 116))
    i += 2
