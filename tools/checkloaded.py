"""Checks that the fast-travel code/table from the image are present in a RAM snapshot, and finds the map object.

usage: python checkloaded.py "patched.bin" ram_snapshot.bin
"""
import os, struct, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
sys.path.insert(0, os.path.join(here, "..", "patches"))
from mips import Disc
import patch_fast_travel as P

import overlay_loc as L
disc = Disc(sys.argv[1])
ram = open(sys.argv[2], "rb").read()
lba, cnt = L.location(sys.argv[1])
img = disc.read(lba, cnt * 2048)
print(f"STSTATUS on this image: LBA {lba}, {cnt} sectors")
a, b = P.END - P.BASE, len(img)
want = img[a:b]
got = ram[P.END - 0x80000000:P.END - 0x80000000 + len(want)]
used = len(want.rstrip(b"\0"))
print(f"bytes after the end of the original file ({len(want)}, {used} used): equal in RAM = {got[:used] == want[:used]}")
print("hook words in RAM:", [f"{struct.unpack_from('<I', ram, P.HOOK - 0x80000000 + i)[0]:08x}" for i in (0, 4)],
      "| image:", [f"{struct.unpack_from('<I', img, P.HOOK - P.BASE + i)[0]:08x}" for i in (0, 4)])
evo_hook = 0x8008941C
print("evo swap hook in RAM:", [f"{struct.unpack_from('<I', ram, evo_hook - 0x80000000 + i)[0]:08x}" for i in (0, 4)],
      "| image:", [f"{struct.unpack_from('<I', img, evo_hook - P.BASE + i)[0]:08x}" for i in (0, 4)])

# find the map object: it has 46 flag words at +172 and the selected icon at +388 (0..46)
W = struct.unpack("<%dI" % (len(ram) // 4), ram)
cands = []
for i in range(0x80000 // 4, len(W) - 120):
    base = i * 4
    flags = W[i + 43:i + 43 + 46]                # +172
    sel = W[i + 97]                              # +388
    if all(f in (0, 1) for f in flags) and sum(flags) >= 3 and sel <= 46 and W[i + 98] == sel:
        cands.append((0x80000000 + base, sum(flags), sel))
print("map object candidates (addr, unlocked, selected):", [(hex(a), n, s) for a, n, s in cands[:6]])
for a, n, s in cands[:1]:
    o = a - 0x80000000
    fl = struct.unpack_from("<46I", ram, o + 172)
    print("unlocked icon ids:", [i + 1 for i, f in enumerate(fl) if f])
