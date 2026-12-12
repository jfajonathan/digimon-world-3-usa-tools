"""Prints printable ASCII strings (>= 5 chars) of the executable that look like file names / paths (read-only)."""
import re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import Disc

exe = Disc(sys.argv[1]).read(24, 919552)[0x800:]
pat = re.compile(rb"[ -~]{5,}")
keys = [k.encode() for k in sys.argv[2:]] or [b"PRO", b"DAT", b"STR", b".BIN", b"\\"]
for m in pat.finditer(exe):
    s = m.group()
    if any(k in s for k in keys):
        print(f"{0x80010000 + m.start():08x}  {s.decode()[:90]}")
