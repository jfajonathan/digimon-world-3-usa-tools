"""Reads a PPF file as plain data (never applies or executes it) and summarises its changes."""
import struct, sys, collections

p = open(sys.argv[1], "rb").read()
print("magic:", p[:5], "version byte:", p[5], "| description:", p[6:56].decode("latin1").strip())
ver = p[5]
assert p[:3] == b"PPF"
imagetype, blockcheck, undo = p[56], p[57], p[58]
pos = 60
if blockcheck:
    pos += 1024
print("imagetype", imagetype, "blockcheck", blockcheck, "undo", undo, "records start at", pos)
recs = []
while pos < len(p):
    off = struct.unpack_from("<Q", p, pos)[0]
    n = p[pos + 8]
    data = p[pos + 9:pos + 9 + n]
    if undo:
        pos += n
    recs.append((off, data))
    pos += 9 + n
print("records:", len(recs), "| bytes changed:", sum(len(d) for _, d in recs))

# group by 2352-byte sector -> user LBA + offset inside sector
by_sector = collections.defaultdict(list)
for off, data in recs:
    for i, b in enumerate(data):
        o = off + i
        by_sector[o // 2352].append((o % 2352, b))
print("sectors touched:", len(by_sector))
lbas = sorted(by_sector)
runs, start = [], lbas[0]
for a, b in zip(lbas, lbas[1:] + [None]):
    if b != a + 1:
        runs.append((start, a)); start = b
print("sector runs (lba range):", [(s, e) for s, e in runs])
bad = [lba for lba, v in by_sector.items() if any(o < 24 or o >= 24 + 2048 for o, _ in v)]
print("sectors with changes outside the 2048 data area (header/EDC/ECC):", len(bad), "of", len(by_sector))
