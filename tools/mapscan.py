"""Scans overlays for the world-map UI object: loads of offsets 384/388 and switch chains on location ids."""
import struct, sys, os, collections
sys.path.insert(0, os.path.dirname(__file__))
from mips import *

disc = Disc(sys.argv[1])
BASE = 0x80082448
LOC_IDS = {0x14, 0x1e, 0x21, 0x12, 0x16, 0x15, 0x0c, 0x0e, 0x07, 0x17, 0x0f, 0x18, 0x19, 0x10, 0x1f, 0x20, 0x25, 0x2b, 0x26, 0x2d, 0x2c, 0x0d}
for name in ("STSTATUS", "FIELDSTG", "STAGSLCT", "STPLNMET", "STGDGLAB", "CNTY_SEL"):
    lba, size = {"STSTATUS": (897, 99780), "FIELDSTG": (556, 100168), "STAGSLCT": (709, 19188), "STPLNMET": (883, 27708),
                 "STGDGLAB": (802, 53644), "CNTY_SEL": (553, 5956)}[name]
    buf = disc.read(lba, size)
    n = len(buf) // 4
    W = struct.unpack("<%dI" % n, buf[:n * 4])
    offs = collections.Counter()
    for w in W:
        if w >> 26 in (0x23, 0x2B) and (w & 0xFFFF) in (384, 388, 372):
            offs[w & 0xFFFF] += 1
    # long runs of  "ori/addiu t0,zero,K ; beq v1,t0"  (switch chains)
    chains = []
    i = 0
    while i < n - 2:
        j, ks = i, []
        while j < n - 2 and (W[j] >> 26 in (0x0D, 0x09)) and (W[j] >> 21 & 31) == 0 and W[j + 1] >> 26 == 4:
            ks.append(W[j] & 0xFFFF); j += 3
        if len(ks) >= 8:
            chains.append((BASE + i * 4, len(ks), ks[:12])); i = j
        else:
            i += 1
    print(name, "loads/stores at +372/+384/+388:", dict(offs), "| switch chains >=8:", [(hex(a), c, k) for a, c, k in chains])
