import re, struct, sys
f = open(sys.argv[1], "rb")
def read_file(lba, size):
    out = b""
    for i in range((size + 2047) // 2048):
        f.seek((lba + i) * 2352 + 24)
        out += f.read(2048)
    return out[:size]

files = {"STSTATUS": (897, 99780), "SDIGIEDT": (672, 13580), "STGDGLAB": (802, 53644), "STFGTREP": (789, 25932)}
for name, (lba, size) in files.items():
    d = read_file(lba, size)
    print(f"== {name} lba {lba} size {size}")
    print("  header:", " ".join(f"{w:08x}" for w in struct.unpack_from("<8I", d)))
    zeros = max((len(m.group()) for m in re.finditer(rb"\x00{64,}", d)), default=0)
    print("  longest zero run:", zeros, "| trailing zero bytes:", len(d) - len(d.rstrip(b"\x00")))

exe = read_file(24, 919552)
print("== SLUS_014.36 header:", " ".join(f"{w:08x}" for w in struct.unpack_from("<8I", exe, 0x10)[:6]))
base = struct.unpack_from("<I", exe, 0x18)[0]
words = struct.unpack("<%dI" % (len(exe) // 4 - 512), exe[0x800:0x800 + 4 * (len(exe) // 4 - 512)])
for name, (lba, size) in files.items():
    idx = [i for i, w in enumerate(words) if w == lba]
    near = [(hex(base + 0x800 + 4 * i - 0x800 + 0), [words[i + k] for k in range(-1, 3)]) for i in idx if size in words[max(i - 3, 0):i + 4]]
    print(f"  {name}: words equal to LBA {lba}: {len(idx)}; with size nearby: {near[:3]}")
