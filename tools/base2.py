import sys
sys.path.insert(0, sys.argv[2])
from mips import *

d = Disc(sys.argv[1])
buf = d.read(*FILES["STFGTREP"])
for base in (0x80082448, 0x80083000):
    off = 0x80086174 - base
    rows = [struct.unpack_from("<3I", buf, off + 12 * i) for i in range(8)]
    print(f"base {base:#x}: reward table candidate at file offset {off:#x}:", rows)
