"""READ-ONLY monitor: logs changes of the stage/position struct and of the loaded overlay."""
import ctypes as C, ctypes.wintypes as W, struct, sys, time, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import Disc, FILES

pid, disc_path, out, seconds = int(sys.argv[1]), sys.argv[2], sys.argv[3], float(sys.argv[4])
disc = Disc(disc_path)
exe = disc.read(24, 919552)
sig = exe[0x800 + 0x8000:0x800 + 0x8000 + 64]
heads = {}
for n, (lba, size) in {"FIELDSTG": (556, 100168), "STSTATUS": (897, 99780), "STGDGLAB": (802, 53644),
                       "STAGSLCT": (709, 19188), "STPLNMET": (883, 27708), "CNTY_SEL": (553, 5956),
                       "STITSHOP": (862, 41916), "STGTRAIN": (841, 41928), "FIGHTSTG": (605, 135352),
                       "STFGTREP": (789, 25932), "WFIGHTMN": (946, 20600), "STGMCARD": (829, 23356)}.items():
    heads[disc.read(lba, 64)] = n

k = C.WinDLL("kernel32", use_last_error=True)
class MBI(C.Structure):
    _fields_ = [("BaseAddress", C.c_void_p), ("AllocationBase", C.c_void_p), ("AllocationProtect", W.DWORD),
                ("PartitionId", W.WORD), ("RegionSize", C.c_size_t), ("State", W.DWORD),
                ("Protect", W.DWORD), ("Type", W.DWORD)]
k.OpenProcess.restype = W.HANDLE
k.VirtualQueryEx.argtypes = [W.HANDLE, C.c_void_p, C.POINTER(MBI), C.c_size_t]
k.VirtualQueryEx.restype = C.c_size_t
k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]
h = k.OpenProcess(0x0400 | 0x0010, False, pid)

def read(addr, n):
    buf, got = C.create_string_buffer(n), C.c_size_t()
    return buf.raw[:got.value] if k.ReadProcessMemory(h, addr, buf, n, C.byref(got)) else b""

ram, addr, mbi = None, 0, MBI()
while k.VirtualQueryEx(h, addr, C.byref(mbi), C.sizeof(mbi)) and ram is None:
    base, size = mbi.BaseAddress or 0, mbi.RegionSize
    if mbi.State == 0x1000 and not mbi.Protect & 0x101 and 0x200000 <= size <= 0x4000000:
        i = read(base, size).find(sig)
        if i >= 0:
            ram = base + i - 0x18000
    addr = base + size
assert ram, "RAM not found"

f = open(out, "w", buffering=1)
t0, last = time.time(), None
while time.time() - t0 < seconds:
    st = read(ram + 0x4851C, 16)
    hd = read(ram + 0x82448, 64)
    cur = (struct.unpack("<IIII", st), heads.get(hd, "?" if hd.strip(b"\0") else "empty"))
    if cur != last:
        s, ov = cur
        f.write(f"{time.time() - t0:7.2f}s overlay={ov:9s} stage={s[0]:#06x} X={s[1]:#010x} Z={s[2]:#010x} dir={s[3]}\n")
        last = cur
    time.sleep(0.05)
f.write("done\n")
