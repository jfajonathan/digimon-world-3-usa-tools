"""Where do overlays call the equipped-digivolution commit (0x8004AC18) / getter (0x8004AC14) and write +116 arrays? (read-only)"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
files = {"STSTATUS": (897, 99780), "STGDGLAB": (802, 53644), "FIELDSTG": (556, 100168), "FIGHTSTG": (605, 135352),
         "STITSHOP": (862, 41916), "STGTRAIN": (841, 41928)}
FN = {0xAC18 - 0x10000: "commit 0x8004AC18", 0xAC14 - 0x10000: "getter 0x8004AC14", 0xAC10 - 0x10000: "fn 0x8004AC10",
      0xAC1C - 0x10000: "fn 0x8004AC1C"}
for name, (lba, size) in files.items():
    buf = disc.read(lba, size)
    n = len(buf) // 4
    W = struct.unpack("<%dI" % n, buf[:n * 4])
    calls = [(0x80082448 + i * 4, FN[sx(w & 0xFFFF)]) for i, w in enumerate(W)
             if w >> 26 == 0x23 and sx(w & 0xFFFF) in FN and (w >> 21 & 31) in range(1, 32)]
    st116 = [0x80082448 + i * 4 for i, w in enumerate(W) if w >> 26 == 0x29 and (w & 0xFFFF) == 116]
    print(f"{name}: calls via 0x8004AC1x table: {[(hex(a), t) for a, t in calls]}")
    print(f"   sh x,116(..) at: {[hex(a) for a in st116]}")
