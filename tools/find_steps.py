"""Finds loads/stores of 0x80048518 (encounter countdown) in the disc image."""
import struct, sys

data = open(sys.argv[1], "rb").read()
user = b"".join(data[i + 24:i + 2072] for i in range(0, len(data), 2352))
n = len(user) // 4
W = struct.unpack("<%dI" % n, user[:n * 4])
MEM = {0x20, 0x21, 0x23, 0x24, 0x25, 0x28, 0x29, 0x2B}
TARGET = 0x80048518
hits = []
for i, w in enumerate(W):
    if w >> 26 != 0x0F or (w & 0xFFFF) not in (0x8004, 0x8005):
        continue
    reg, base = w >> 16 & 31, (w & 0xFFFF) << 16
    known = {reg: base}
    for j in range(i + 1, min(i + 24, n)):
        x = W[j]
        op, rs, rt = x >> 26, x >> 21 & 31, x >> 16 & 31
        imm = x & 0xFFFF
        simm = imm - 0x10000 if imm & 0x8000 else imm
        if rs in known:
            if op == 0x09:
                known[rt] = known[rs] + simm
                continue
            if op in MEM and known[rs] + simm == TARGET:
                hits.append(j)
        if op in (0x09, 0x23, 0x0F) and rt in known:
            del known[rt]
print("hits:", [hex(h * 4) for h in sorted(set(hits))])
for h in sorted(set(hits))[:12]:
    print("=== user offset", hex(h * 4))
    for k in range(h - 14, h + 16):
        print(f"  {k * 4:07x} {W[k]:08x}")
