"""READ-ONLY monitor, survives emulator restarts: logs stage struct + neighbours + loaded overlay on change."""
import ctypes as C, ctypes.wintypes as W, struct, sys, time, os, subprocess
sys.path.insert(0, os.path.dirname(__file__))
from mips import Disc

disc_path, out, seconds = sys.argv[1], sys.argv[2], float(sys.argv[3])
disc = Disc(disc_path)
sig = disc.read(24, 919552)[0x800 + 0x8000:0x800 + 0x8000 + 64]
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
k.CloseHandle.argtypes = [W.HANDLE]

def pid_of():
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "(Get-Process duckstation-qt-x64-ReleaseLTCG -ErrorAction SilentlyContinue | Select-Object -First 1).Id"],
                       capture_output=True, text=True).stdout.strip()
    return int(r) if r.isdigit() else None

def attach(pid):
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
    return h, read, ram

f = open(out, "a", buffering=1)
t0, last, pid, ctx = time.time(), None, None, None
f.write(f"--- monitor2 started {time.strftime('%H:%M:%S')}\n")
while time.time() - t0 < seconds:
    try:
        if ctx is None:
            pid = pid_of()
            if pid:
                h, read, ram = attach(pid)
                ctx = (h, read, ram) if ram else None
                if ctx:
                    f.write(f"{time.strftime('%H:%M:%S')} attached pid {pid}\n")
            if ctx is None:
                time.sleep(2); continue
        h, read, ram = ctx
        st = read(ram + 0x4851C, 32)
        hd = read(ram + 0x82448, 64)
        if len(st) < 32:
            raise RuntimeError("read failed")
        cur = (st, heads.get(hd, "?" if hd.strip(b"\0") else "empty"))
        if cur != last:
            w = struct.unpack("<8I", st)
            f.write(f"{time.strftime('%H:%M:%S')} {cur[1]:9s} stage={w[0]:#05x} X={w[1]:#09x} Z={w[2]:#09x} "
                    f"d={w[3]} | +30={w[5]:#06x} +34={w[6]:#010x} +38={w[7]:#04x}\n")
            last = cur
        time.sleep(0.1)
    except Exception as e:
        f.write(f"{time.strftime('%H:%M:%S')} lost emulator ({e})\n")
        ctx, last = None, None
        time.sleep(2)
f.write("done\n")
