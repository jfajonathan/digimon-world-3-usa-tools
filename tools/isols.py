"""Lists the ISO9660 tree of a MODE2/2352 image (read-only)."""
import struct, sys

f = open(sys.argv[1], "rb")
def sector(n):
    f.seek(n * 2352 + 24)
    return f.read(2048)

pvd = sector(16)
root = struct.unpack_from("<I", pvd, 156 + 2)[0], struct.unpack_from("<I", pvd, 156 + 10)[0]

def walk(lba, size, path):
    data = b"".join(sector(lba + i) for i in range((size + 2047) // 2048))
    pos = 0
    while pos < size:
        n = data[pos]
        if n == 0:
            pos = (pos // 2048 + 1) * 2048
            continue
        rec = data[pos:pos + n]
        e_lba, e_size = struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0]
        flags, nlen = rec[25], rec[32]
        name = rec[33:33 + nlen].decode("ascii", "replace")
        pos += n
        if name in ("\x00", "\x01"):
            continue
        if flags & 2:
            print(f"{path}{name}/")
            walk(e_lba, e_size, f"{path}{name}/")
        else:
            print(f"{e_lba:7d} {e_size:10d}  {path}{name}")

walk(*root, "/")
