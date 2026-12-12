import struct, sys
lo, hi = int(sys.argv[1], 16), int(sys.argv[2], 16)
snaps = [(n, open(n, "rb").read()) for n in sys.argv[3:]]
print("addr      " + "  ".join(n.split("\\")[-1][:14].ljust(14) for n, _ in snaps))
for a in range(lo, hi, 4):
    row = [struct.unpack_from("<I", d, a - 0x80000000)[0] for _, d in snaps]
    print(f"{a:08x}  " + "  ".join(f"{v:08x}".ljust(14) for v in row) + ("   <-- differs" if len(set(row)) > 1 else ""))
