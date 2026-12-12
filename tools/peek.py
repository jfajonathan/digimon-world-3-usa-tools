"""READ-ONLY: locate PS1 RAM inside the running DuckStation and watch the encounter countdown."""
import ctypes as C, ctypes.wintypes as W, struct, sys, time

pid, disc, seconds = int(sys.argv[1]), sys.argv[2], float(sys.argv[3])

with open(disc, "rb") as f:
    data = f.read()
user = b"".join(data[i + 24:i + 2072] for i in range(0, len(data), 2352))
CODE_U, CODE_R = 0x1253D0, 0x91818          # countdown setter inside the field overlay
sig = user[CODE_U:CODE_U + 0x30]

k = C.WinDLL("kernel32", use_last_error=True)
class MBI(C.Structure):
    _fields_ = [("BaseAddress", C.c_void_p), ("AllocationBase", C.c_void_p), ("AllocationProtect", W.DWORD),
                ("PartitionId", W.WORD), ("RegionSize", C.c_size_t), ("State", W.DWORD),
                ("Protect", W.DWORD), ("Type", W.DWORD)]
k.OpenProcess.restype = W.HANDLE
k.VirtualQueryEx.argtypes = [W.HANDLE, C.c_void_p, C.POINTER(MBI), C.c_size_t]
k.VirtualQueryEx.restype = C.c_size_t
k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]
h = k.OpenProcess(0x0400 | 0x0010, False, pid)      # QUERY_INFORMATION | VM_READ only
assert h, C.get_last_error()

def read(addr, n):
    buf, got = C.create_string_buffer(n), C.c_size_t()
    return buf.raw[:got.value] if k.ReadProcessMemory(h, addr, buf, n, C.byref(got)) else b""

found, addr, mbi = [], 0, MBI()
while k.VirtualQueryEx(h, addr, C.byref(mbi), C.sizeof(mbi)) and len(found) < 1:
    base, size = mbi.BaseAddress or 0, mbi.RegionSize
    if mbi.State == 0x1000 and not mbi.Protect & 0x101 and 0x200000 <= size <= 0x4000000:
        blob = read(base, size)
        i = blob.find(sig)
        if i >= 0 and i - CODE_R >= 0:
            found.append(base + i - CODE_R)
    addr = base + size
if not found:
    sys.exit("field code not found in memory (game may be in a battle or menu)")
ram = found[0]
word = lambda a: struct.unpack("<i", read(ram + a, 4))[0]
print("PS1 RAM located; countdown samples (time, value, flag 0x80042728):")
last, t0 = None, time.time()
while True:
    cur = (word(0x48518), word(0x42728))
    if cur != last:
        print(f"  {time.time() - t0:6.2f}s  {cur[0]:>10}  {cur[1]}", flush=True)
        last = cur
    if time.time() - t0 >= seconds:
        break
    time.sleep(0.05)
print("final:", last)
