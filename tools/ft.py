import struct, sys
ram = open(sys.argv[1], "rb").read()
base = 0x800450C0
for a in range(base, base + 0x1F0, 4 * 4):
    w = struct.unpack_from("<4I", ram, a - 0x80000000)
    print(f"{a:08x}  " + " ".join(f"{x:08x}" for x in w) + "   " + " ".join(f"{x:6d}" for x in w))
