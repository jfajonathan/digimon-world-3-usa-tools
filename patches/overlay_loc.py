"""Where is STSTATUS.PRO on a given image? Reads the executable's file tables (read-only helpers shared by the patches).

The game keeps two parallel tables in the executable (documented by the dw3_decomp project, confirmed on this disc):
  - first sector of each file  : u32 array, STSTATUS entry at 0x8004535C (original value 897)
  - sector count of each file  : u16 array, STSTATUS entry at 0x800471C6 (original value 49)
The overlay is read as that many whole sectors and copied to 0x80082448.
"""
import struct

OV_BASE = 0x80082448
LBA_ENTRY = 0x8004535C
COUNT_ENTRY = 0x800471C6
ORIG_LBA, ORIG_SECTORS, ORIG_SIZE = 897, 49, 99780


def exe_raw(ram):
    """Raw image offset of a byte of the executable (header 0x800, file starts at LBA 24; 2048 data bytes per sector)."""
    off = (ram - 0x80010000) + 0x800
    return (24 + off // 2048) * 2352 + 24 + off % 2048


def read_exe(f, ram, n):
    out = b""
    while n:
        r = exe_raw(ram)
        k = min(n, 2048 - (r - 24) % 2352)
        f.seek(r)
        out += f.read(k)
        ram, n = ram + k, n - k
    return out


def write_exe(f, ram, data):
    while data:
        r = exe_raw(ram)
        k = min(len(data), 2048 - (r - 24) % 2352)
        f.seek(r)
        f.write(data[:k])
        ram, data = ram + k, data[k:]


def location(path):
    """(first LBA, sector count) of STSTATUS.PRO on the image."""
    with open(path, "rb") as f:
        lba = struct.unpack("<I", read_exe(f, LBA_ENTRY, 4))[0]
        cnt = struct.unpack("<H", read_exe(f, COUNT_ENTRY, 2))[0]
    return lba, cnt


def ov_raw(lba, ram):
    off = ram - OV_BASE
    return (lba + off // 2048) * 2352 + 24 + off % 2048


def pieces(lba, ram, data):
    """Splits a write at sector boundaries (2048 data bytes per 2352-byte sector)."""
    while data:
        r = ov_raw(lba, ram)
        n = min(len(data), 2048 - (r - 24) % 2352)
        yield r, data[:n]
        data, ram = data[n:], ram + n
