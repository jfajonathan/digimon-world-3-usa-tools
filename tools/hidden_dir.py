"""Parses the ISO-style directory records hidden in the raw area (read-only)."""
import struct, sys

f = open(sys.argv[1], "rb")
start, count = int(sys.argv[2]), int(sys.argv[3])
rows = []
for lba in range(start, start + count):
    f.seek(lba * 2352 + 24)
    d = f.read(2048)
    pos = 0
    while pos < 2048:
        n = d[pos]
        if n < 34:
            pos += 1 if n == 0 else n
            if n == 0:
                break
            continue
        rec = d[pos:pos + n]
        nlen = rec[32]
        name = rec[33:33 + nlen]
        if nlen and all(32 <= c < 127 for c in name):
            rows.append((struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0], name.decode(), rec[25]))
        pos += n
seen = set()
for lba, size, name, flags in rows:
    if (lba, name) in seen: continue
    seen.add((lba, name))
    print(f"{lba:7d} {size:9d} {'D' if flags & 2 else ' '} {name}")
