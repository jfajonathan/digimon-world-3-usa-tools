import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
which, lo, hi = sys.argv[2], int(sys.argv[3], 16), int(sys.argv[4], 16)
if which == "exe":
    buf, base = disc.read(24, 919552)[0x800:], 0x80010000
else:
    lba, size = {"FIELDSTG": (556, 100168), "STSTATUS": (897, 99780), "WFIGHTMN": (946, 20600),
                 "STGDGLAB": (802, 53644), "STFGTREP": (789, 25932), "FIGHTSTG": (605, 135352),
                 "STITSHOP": (862, 41916), "STGTRAIN": (841, 41928)}[which]
    buf, base = disc.read(lba, size), 0x80082448
for a, w, t in disasm(buf, base, lo, hi):
    print(f"{a:08x} {w:08x} {t}")
