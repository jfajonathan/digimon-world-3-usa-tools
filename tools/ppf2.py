import struct, sys, collections
sys.path.insert(0, sys.argv[3])
from mips import *

p = open(sys.argv[1], "rb").read()
disc = Disc(sys.argv[2])
pos, recs = 60, []
while pos < len(p):
    off = struct.unpack_from("<Q", p, pos)[0]
    n = p[pos + 8]
    recs.append((off, p[pos + 9:pos + 9 + n]))
    pos += 9 + n
# per-sector data-area changes (ignore header/EDC/ECC bytes)
ch = collections.defaultdict(dict)
for off, data in recs:
    for i, b in enumerate(data):
        o = off + i
        s, so = o // 2352, o % 2352
        if 24 <= so < 24 + 2048:
            ch[s][so - 24] = b
print("sectors with real data changes:", len(ch), "| data bytes changed:", sum(len(v) for v in ch.values()))
sizes = {lba: len(v) for lba, v in ch.items()}
print("changed bytes per sector (first 40):", sorted(sizes.items())[:40])

def runs(d):
    ks, out, s, prev = sorted(d), [], None, None
    for k in ks:
        if s is None: s = prev = k
        elif k == prev + 1: prev = k
        else: out.append((s, prev)); s = prev = k
    if s is not None: out.append((s, prev))
    return out

for lba in sorted(ch):
    if lba > 1000 and lba not in (142734,): continue
    cur = disc.read(lba, 2048)          # USA disc data at the same LBA
    print(f"== LBA {lba}: {len(ch[lba])} changed bytes; runs (offset,len):", [(a, b - a + 1) for a, b in runs(ch[lba])][:12])
    for a, b in runs(ch[lba])[:4]:
        new = bytes(ch[lba][i] for i in range(a, b + 1))
        old = cur[a:b + 1]
        print(f"   +{a:#05x} new {new[:24].hex()}  | USA now {old[:24].hex()}")
