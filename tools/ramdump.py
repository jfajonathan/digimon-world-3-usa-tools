"""READ-ONLY: finds PS1 RAM in the running DuckStation and saves a 2 MB snapshot; identifies the loaded overlay."""
import ctypes as C, ctypes.wintypes as W, struct, sys, time, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import Disc, FILES

pid, disc_path, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
disc = Disc(disc_path)
exe = disc.read(24, 919552)
SIG_OFF = 0x800 + 0x8000                       # exe offset -> RAM 0x80018000
sig = exe[SIG_OFF:SIG_OFF + 64]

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
assert h, C.get_last_error()

def read(addr, n):
    buf, got = C.create_string_buffer(n), C.c_size_t()
    return buf.raw[:got.value] if k.ReadProcessMemory(h, addr, buf, n, C.byref(got)) else b""

ram_host, addr, mbi = None, 0, MBI()
while k.VirtualQueryEx(h, addr, C.byref(mbi), C.sizeof(mbi)) and ram_host is None:
    base, size = mbi.BaseAddress or 0, mbi.RegionSize
    if mbi.State == 0x1000 and not mbi.Protect & 0x101 and 0x200000 <= size <= 0x4000000:
        blob = read(base, size)
        i = blob.find(sig)
        if i >= 0:
            ram_host = base + i - 0x18000
    addr = base + size
if ram_host is None:
    sys.exit("RAM not found")
ram = read(ram_host, 0x200000)
open(out, "wb").write(ram)
print("saved", out, len(ram))

# which overlay is loaded at 0x80082448 ?
for name in ("STSTATUS", "STGDGLAB", "STFGTREP"):
    f = disc.read(*FILES[name])[:4096]
    at = ram[0x82448 - 0:0x82448 + 4096] if False else ram[0x82448:0x82448 + 4096]
    print(f"  {name}: first 4 KB identical = {f == at}")
