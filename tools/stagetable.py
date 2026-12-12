import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
exe = disc.read(24, 919552)
W = struct.unpack("<%dI" % (len(exe) // 4), exe)
# consecutive WSTAG LBAs: 965, 970, 973, 978 ...
want = [965, 970, 973, 978]
for i in range(len(W) - 40):
    for stride in range(1, 9):
        if all(W[i + k * stride] == want[k] for k in range(4)):
            ram = 0x80010000 + (i * 4 - 0x800)
            print(f"stage table candidate: exe word {i}, RAM {ram:#x}, stride {stride} words")
            for k in range(0, 14):
                print("   ", [W[i + k * stride + j] for j in range(stride)])
print("---- other LBA tables: files of the hidden dir appear in the exe as plain LBA words")
for name, lba in (("FIELDSTG", 556), ("STSTATUS", 897), ("STGDGLAB", 802), ("WSTAG200", 965)):
    hits = [i for i, w in enumerate(W) if w == lba]
    print(name, lba, "-> exe RAM addrs", [hex(0x80010000 + i * 4 - 0x800) for i in hits])
