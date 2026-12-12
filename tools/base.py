import sys
sys.path.insert(0, sys.argv[2])
from mips import *

d = Disc(sys.argv[1])
for name in ("STFGTREP", "STSTATUS", "STGDGLAB"):
    buf = d.read(*FILES[name])
    ptrs = struct.unpack_from("<8I", buf)
    print("==", name, "first pointers:", [hex(p) for p in ptrs])
    # candidate base: the pointers are function/table addresses inside the file
    for base in (0x80082448, 0x80083000, 0x80082000, 0x80083a04 - 0x1000):
        off = ptrs[0] - base
        ok = 0 <= off < len(buf) - 8
        first = [dis(struct.unpack_from("<I", buf, off + i)[0], 0) for i in (0, 4, 8)] if ok else None
        print(f"  base {base:#x}: file offset of ptr0 = {off:#x}", first)
