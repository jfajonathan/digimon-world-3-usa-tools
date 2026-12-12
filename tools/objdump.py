"""Dumps words of a heap object from a RAM snapshot and a jump table (read-only).

usage: python objdump.py ram.bin object_addr nwords [table_addr n]
"""
import struct, sys
ram = open(sys.argv[1], "rb").read()
obj, nw = int(sys.argv[2], 16), int(sys.argv[3])
for k in range(0, nw, 4):
    ws = struct.unpack_from("<4I", ram, obj - 0x80000000 + 4 * k)
    print(f"+{4 * k:4d} ({4 * k:#05x}): " + " ".join(f"{w:08x}" for w in ws) + "   " + " ".join(f"{struct.unpack('<i', struct.pack('<I', w))[0]:>10d}" for w in ws))
if len(sys.argv) > 5:
    t, n = int(sys.argv[4], 16), int(sys.argv[5])
    print("jump table:", [f"{i}:{struct.unpack_from('<I', ram, t - 0x80000000 + 4 * i)[0]:08x}" for i in range(n)])
