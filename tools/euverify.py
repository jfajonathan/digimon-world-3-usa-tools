"""Cross-checks the European addresses: function-pointer slots and object field offsets (read-only).

usage: python euverify.py usa.bin eu.bin
"""
import collections, struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import sx
from eumatch import read, words, find, USA_BASE, EU_BASE

usa, eu = sys.argv[1], sys.argv[2]
ux = words(read(usa, 24, 919552)[0x800:])
ex = words(read(eu, 24, 923648)[0x800:])
EB = 0x80010000
print("-- function pointer slots (slot: function)")
for slot in (0x8004ABF4, 0x8004AC18, 0x8004AC24, 0x8004AC2C, 0x8005C448):
    f = ux[(slot - EB) // 4]
    if not (EB <= f < 0x80060000):
        print(f"   usa {slot:08x}: not a static pointer ({f:08x})")
        continue
    j, s, s2 = find(ux, ex, (f - EB) // 4, 0, 40)
    ef = EB + j * 4
    slots = [EB + k * 4 for k, w in enumerate(ex) if w == ef]
    print(f"   usa {slot:08x}: {f:08x} -> eu fn {ef:08x} (score {s:.2f}, next {s2:.2f}) stored at {[hex(x) for x in slots]}")

print("-- field offsets used through non-stack registers (usa only / eu only)")
for name, (ul, us), (el, es), funcs in (
        ("STSTATUS", (897, 99780), (903, 100936),
         {"evo page": (0x8008927C, 0x800897C4), "list names": (0x80087D5C, 0x80087F5C),
          "map move/input": (0x80097A68, 0x80097F2C), "map hit test": (0x80097644, 0x800977F8),
          "fill icons": (0x800999CC, 0x80099A94)}),
        ("STFGTREP", (789, 25932), (795, 26104), {"getDigimonExp": (0x80086010, 0x80086174)})):
    u, e = words(read(usa, ul, us)), words(read(eu, el, es))
    for label, (lo, hi) in funcs.items():
        a, b = (lo - USA_BASE) // 4, (hi - USA_BASE) // 4
        j, s, _ = find(u, e, a, 0, min(b - a, 120))
        def offs(W, i, n):
            c = collections.Counter()
            for w in W[i:i + n]:
                op, base = w >> 26, w >> 21 & 31
                if op in (0x20, 0x21, 0x23, 0x24, 0x25, 0x28, 0x29, 0x2B) and base != 29 and 0 <= sx(w & 0xFFFF) < 0x200:
                    c[sx(w & 0xFFFF)] += 1
            return c
        cu, ce = offs(u, a, b - a), offs(e, j, b - a)
        print(f"   {label:15s} usa {lo:08x} eu {EU_BASE + j * 4:08x} score {s:.2f}: usa-only {dict(cu - ce)} eu-only {dict(ce - cu)}")
print("-- sound id constants near the map/evo code")
e = words(read(eu, 903, 100936))
print("   ori a0,a0,0x513e in eu status:", sum(w == 0x3484513E for w in e), "| in usa:", sum(w == 0x3484513E for w in words(read(usa, 897, 99780))))
print("-- padding after STSTATUS zero:", not any(read(eu, 903, 50 * 2048)[100936:]))
