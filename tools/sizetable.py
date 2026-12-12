"""Looks for file sizes / sector counts of known overlays inside the executable (read-only)."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import Disc

exe = Disc(sys.argv[1]).read(24, 919552)[0x800:]
n = len(exe) // 4
W = struct.unpack("<%dI" % n, exe[:n * 4])
H = struct.unpack("<%dH" % (len(exe) // 2), exe[:len(exe) // 2 * 2])
files = {"STSTATUS": (897, 99780), "STGDGLAB": (802, 53644), "FIELDSTG": (556, 100168), "STFGTREP": (789, 25932)}
for name, (lba, size) in files.items():
    sectors = (size + 2047) // 2048
    print(f"== {name}: lba {lba}, size {size}, sectors {sectors}")
    for label, val in (("size word", size), ("sector count word", sectors), ("lba+sectors", lba + sectors)):
        hits = [hex(0x80010000 + i * 4) for i, w in enumerate(W) if w == val]
        print(f"   {label} {val}: {hits[:8]}")
# the LBA table is sorted? print consecutive entries around STSTATUS and the next entries
i = W.index(897)
print("words around LBA 897 (exe addr %#x):" % (0x80010000 + i * 4), W[i - 6:i + 8])
