"""Counts occurrences of 32-bit little-endian addresses anywhere in the disc's user data (read-only).

usage: python discgrep.py image.bin 80024694 8002d1ec ...
"""
import re, struct, sys
data = open(sys.argv[1], "rb").read()
user = b"".join(data[i + 24:i + 2072] for i in range(0, len(data), 2352))
for t in sys.argv[2:]:
    pat = struct.pack("<I", int(t, 16))
    hits = [m.start() for m in re.finditer(re.escape(pat), user)]
    print(f"{t}: {len(hits)} occurrences", [f"lba {h // 2048} +{h % 2048:#x}" for h in hits[:6]])
