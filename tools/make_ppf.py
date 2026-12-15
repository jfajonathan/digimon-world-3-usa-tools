"""Make and check PPF3 patches for raw (2352 bytes/sector) disc images.

  python make_ppf.py make  original.bin patched.bin out.ppf ["description"]
  python make_ppf.py check original.bin patched.bin out.ppf   # applies the PPF to a copy in memory-light mode and compares

The PPF holds only the bytes that differ (no undo data, so no original game bytes). Offsets are raw image offsets, which is
what DuckStation uses. Put the .ppf next to the image with the same base name: "Game.bin" + "Game.ppf".
"""
import hashlib, struct, sys

CHUNK = 1 << 20


def diff_runs(a_path, b_path, merge_gap=8):
    runs = []                                    # [start, bytearray]
    with open(a_path, "rb") as fa, open(b_path, "rb") as fb:
        pos = 0
        while True:
            a, b = fa.read(CHUNK), fb.read(CHUNK)
            assert len(a) == len(b), "images have different sizes"
            if not a:
                break
            if a != b:
                for i in range(len(a)):
                    if a[i] != b[i]:
                        o = pos + i
                        if runs and o - (runs[-1][0] + len(runs[-1][1])) <= merge_gap:
                            r = runs[-1]
                            gap = o - (r[0] + len(r[1]))
                            r[1] += fb_byte(b_path, r[0] + len(r[1]), gap) + bytes([b[i]]) if gap else bytes([b[i]])
                        else:
                            runs.append([o, bytearray([b[i]])])
            pos += len(a)
    return runs


_cache = {}


def fb_byte(path, off, n):
    with open(path, "rb") as f:
        f.seek(off)
        return f.read(n)


def write_ppf(orig, patched, out, desc="Digimon World mods"):
    runs = diff_runs(orig, patched)
    with open(orig, "rb") as f:
        f.seek(0x9320)
        block = f.read(1024)
    head = b"PPF30" + bytes([2]) + desc.encode("ascii", "replace")[:50].ljust(50) + bytes([0, 1, 0, 0])
    with open(out, "wb") as g:
        g.write(head + block)
        for start, data in runs:
            for i in range(0, len(data), 255):
                part = bytes(data[i:i + 255])
                g.write(struct.pack("<QB", start + i, len(part)) + part)
    total = sum(len(d) for _, d in runs)
    print(f"{out}: {len(runs)} runs, {total} bytes changed")


def read_ppf(path):
    with open(path, "rb") as f:
        d = f.read()
    assert d[:5] == b"PPF30" and d[5] == 2, "not PPF3"
    block, undo = d[57], d[58]                   # 56 = image type, 59 = dummy
    p = 60 + (1024 if block else 0)
    recs = []
    while p < len(d):
        off, n = struct.unpack_from("<QB", d, p)
        recs.append((off, d[p + 9:p + 9 + n]))
        p += 9 + n + (n if undo else 0)
    return recs


def check(orig, patched, ppf):
    recs = read_ppf(ppf)
    recs.sort()
    ha, hb = hashlib.md5(), hashlib.md5()
    with open(orig, "rb") as f, open(patched, "rb") as g:
        pos, ri = 0, 0
        while True:
            a, b = bytearray(f.read(CHUNK)), g.read(CHUNK)
            if not a:
                break
            while ri < len(recs) and recs[ri][0] < pos + len(a):
                off, data = recs[ri]
                assert off + len(data) <= pos + len(a), "record crosses a chunk"
                a[off - pos:off - pos + len(data)] = data
                ri += 1
            ha.update(a)
            hb.update(b)
            pos += len(a)
    ok = ha.hexdigest() == hb.hexdigest()
    print("original + PPF == patched image:", ok, ha.hexdigest())
    return ok


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "make":
        write_ppf(sys.argv[2], sys.argv[3], sys.argv[4], *(sys.argv[5:6]))
    elif cmd == "check":
        sys.exit(0 if check(*sys.argv[2:5]) else 1)
