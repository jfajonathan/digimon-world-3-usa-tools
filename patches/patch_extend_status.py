"""Moves STSTATUS.PRO into the free DUMMY.;1 area of the disc with extra sectors, to make room for new code.

usage: python patch_extend_status.py "input.bin" "output.bin" [extra_sectors=4]

The overlay keeps its 49 sectors of data; extra zero sectors follow it, so after it is loaded (at 0x80082448) the RAM from
0x8009AC48 up has `extra_sectors * 2048` more bytes that are loaded from disc and can hold code. That RAM belongs to
the overlay slot (the largest overlay, CARDGAME, reaches 0x800A4CA4; stages load there), so up to 20 extra sectors fit.

Only two table entries change: the file's first sector (u32 at 0x8004535C) and its sector count (u16 at 0x800471C6).
The original 49 sectors at LBA 897 are left in place. The ISO directory record is not touched (the game reads through
its own tables). DUMMY.;1 is a 35 MB filler of zero sectors, so nothing of the game is overwritten.

Run it before patch_fast_travel.py / patch_evo_swap.py; they detect the new location by themselves.
"""
import os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlay_loc as L

DUMMY_LBA, DUMMY_SECTORS = 257930, 17229
NEW_LBA = 258000                                        # inside DUMMY, away from its first/last sectors


def main():
    src, dst = sys.argv[1], sys.argv[2]
    extra = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    assert os.path.abspath(src) != os.path.abspath(dst), "output must differ from the input"
    assert 1 <= extra <= 20, "extra sectors must be 1..20 (the free RAM ends at 0x800A4CA4)"
    total = L.ORIG_SECTORS + extra
    assert DUMMY_LBA <= NEW_LBA and NEW_LBA + total <= DUMMY_LBA + DUMMY_SECTORS - 8
    lba, cnt = L.location(src)
    assert (lba, cnt) == (L.ORIG_LBA, L.ORIG_SECTORS), f"STSTATUS is at {lba}/{cnt}: already moved or a different disc"
    with open(src, "rb") as f:
        old = []
        for i in range(L.ORIG_SECTORS):
            f.seek((L.ORIG_LBA + i) * 2352 + 24)
            old.append(f.read(2048))
        for i in range(total):                          # the destination must be empty, well-formed data sectors
            f.seek((NEW_LBA + i) * 2352)
            s = f.read(2352)
            assert s[24:2072] == bytes(2048), f"destination sector {NEW_LBA + i} is not empty"
            assert s[:12] == bytes([0] + [255] * 10 + [0]) and s[15] == 2 and s[16:20] == bytes([0, 0, 8, 0]), "unexpected sector format"
    with open(src, "rb") as f, open(dst, "wb") as g:
        while chunk := f.read(1 << 24):
            g.write(chunk)
    with open(dst, "r+b") as g:
        for i, data in enumerate(old):                  # only the 2048 data bytes; headers of the DUMMY sectors stay valid
            g.seek((NEW_LBA + i) * 2352 + 24)
            g.write(data)
        L.write_exe(g, L.LBA_ENTRY, struct.pack("<I", NEW_LBA))
        L.write_exe(g, L.COUNT_ENTRY, struct.pack("<H", total))
    assert L.location(dst) == (NEW_LBA, total)
    # verify: the relocated overlay reads back identical, and nothing else changed except the two entries
    with open(dst, "rb") as g, open(src, "rb") as f:
        for i in range(L.ORIG_SECTORS):
            g.seek((NEW_LBA + i) * 2352 + 24)
            assert g.read(2048) == old[i]
    a, b = open(src, "rb").read(), bytearray(open(dst, "rb").read())
    for i in range(total):
        r = (NEW_LBA + i) * 2352 + 24
        b[r:r + 2048] = a[r:r + 2048]
    for ram, orig in ((L.LBA_ENTRY, struct.pack("<I", L.ORIG_LBA)), (L.COUNT_ENTRY, struct.pack("<H", L.ORIG_SECTORS))):
        r = L.exe_raw(ram)
        b[r:r + len(orig)] = orig
    assert bytes(b) == a, "unexpected differences"
    print(f"OK: STSTATUS now at LBA {NEW_LBA} with {total} sectors ({extra} extra = {extra * 2048} bytes after "
          f"{L.OV_BASE + L.ORIG_SECTORS * 2048:#x}); only two table entries and DUMMY data sectors changed")


if __name__ == "__main__":
    main()
