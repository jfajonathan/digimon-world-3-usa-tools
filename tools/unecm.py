"""Decodes an ECM-compressed CD image (.bin.ecm) into raw 2352-byte sectors.

usage: python unecm.py "image.bin.ecm" "image.bin"

EDC/ECC fields are left as zeros (emulators ignore them), so the output is not byte-identical to the original dump.
The input is only read and an existing output is never overwritten.
"""
import sys


def decode(src, dst):
    with open(src, "rb") as f, open(dst, "xb") as g:
        if f.read(4) != b"ECM\0":
            raise ValueError("not an ECM file")
        while True:
            c = f.read(1)[0]
            kind, num, bits = c & 3, c >> 2 & 31, 5
            while c & 0x80:
                c = f.read(1)[0]
                num |= (c & 0x7F) << bits
                bits += 7
            if num == 0xFFFFFFFF:
                break
            num += 1
            if kind == 0:                                   # literal bytes
                while num:
                    chunk = f.read(min(num, 1 << 20))
                    g.write(chunk)
                    num -= len(chunk)
            elif kind == 1:                                 # mode 1 sector
                for _ in range(num):
                    addr, data = f.read(3), f.read(2048)
                    g.write(b"\0" + b"\xff" * 10 + b"\0" + addr + b"\x01" + data + bytes(288))
            elif kind == 2:                                 # mode 2 form 1: subheader + data
                for _ in range(num):
                    s = f.read(0x804)
                    g.write(s[:4] + s + bytes(280))
            else:                                           # mode 2 form 2
                for _ in range(num):
                    s = f.read(0x918)
                    g.write(s[:4] + s + bytes(4))


if __name__ == "__main__":
    decode(sys.argv[1], sys.argv[2])
    import os
    size = os.path.getsize(sys.argv[2])
    print(f"written {size} bytes = {size / 2352} sectors")
