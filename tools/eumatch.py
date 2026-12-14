"""Finds the European counterpart of USA code by instruction skeleton, and translates the addresses it uses (read-only).

usage: python eumatch.py usa.bin eu.bin
Prints, for every code location and global the patches need, the European address and how good the match is.
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from mips import sx

USA_BASE, EU_BASE = 0x80082448, 0x80082CB0
FILES = {"STSTATUS": ((897, 99780), (903, 100936)), "STFGTREP": ((789, 25932), (795, 26104))}


def read(path, lba, size):
    out = bytearray()
    with open(path, "rb") as f:
        for i in range((size + 2047) // 2048):
            f.seek((lba + i) * 2352 + 24)
            out += f.read(2048)
    return bytes(out[:size])


def words(b):
    return struct.unpack("<%dI" % (len(b) // 4), b[:len(b) // 4 * 4])


def skel(w):
    op = w >> 26
    if op == 0:
        return w & 0xFFFF_FFFF if (w & 63) not in (0x0D,) else w & 63
    if op in (2, 3):
        return op << 26
    if op in (1, 4, 5, 6, 7):
        return w & 0xFFFF0000
    return w & 0xFFFF0000            # immediates (address halves, offsets) may differ between versions


def find(u, e, ui, before=24, after=24):
    """Best position in e for index ui of u: (eu_index, score, runner_up_score)."""
    lo, hi = max(ui - before, 0), min(ui + after, len(u))
    pat = [skel(w) for w in u[lo:hi]]
    es = [skel(w) for w in e]
    scores = []
    for s in range(0, len(es) - len(pat) + 1):
        hit = sum(a == b for a, b in zip(pat, es[s:s + len(pat)]))
        scores.append((hit / len(pat), s))
    scores.sort(reverse=True)
    best, pos = scores[0]
    return pos + (ui - lo), best, scores[1][0]


def address_uses(W):
    """index of instruction -> full address it forms (lui + signed low part)."""
    out = {}
    for i, w in enumerate(W):
        if w >> 26 != 0x0F:
            continue
        reg, hi = w >> 16 & 31, (w & 0xFFFF) << 16
        if not 0x8000 <= (w & 0xFFFF) <= 0x800F:
            continue
        for j in range(i + 1, min(i + 12, len(W))):
            x = W[j]
            op = x >> 26
            if op in (0x09, 0x20, 0x21, 0x23, 0x24, 0x25, 0x28, 0x29, 0x2B) and (x >> 21 & 31) == reg:
                out.setdefault(j, (hi + sx(x & 0xFFFF)) & 0xFFFFFFFF)
            if op == 0x0F and (x >> 16 & 31) == reg:
                break
    return out


if __name__ == "__main__":
    usa, eu = sys.argv[1], sys.argv[2]
    F = {n: (words(read(usa, *a)), words(read(eu, *b))) for n, (a, b) in FILES.items()}
    wanted = {"STSTATUS": [0x80097F0C, 0x80097EB8, 0x800999EC, 0x80099984, 0x800999CC, 0x8008941C, 0x80087D5C,
                           0x80088114, 0x80097F2C, 0x8009746C],
              "STFGTREP": [0x80085010, 0x80085088, 0x80085120, 0x80085148, 0x80086040, 0x80086010, 0x8008604C,
                           0x8008610C, 0x80085CAC]}
    for name, addrs in wanted.items():
        u, e = F[name]
        for a in addrs:
            j, s, s2 = find(u, e, (a - USA_BASE) // 4)
            ea = EU_BASE + j * 4
            print(f"{name} {a:08x} -> {ea:08x}  score {s:.2f} (next {s2:.2f})  usa {u[(a - USA_BASE) // 4]:08x} eu {e[j]:08x}")
    # translate globals: pair up address-forming instructions of matched functions
    pairs = {}
    for name, (u, e) in F.items():
        uu, eu_ = address_uses(u), address_uses(e)
        cache = {}
        for i, a in uu.items():
            if not (0x80040000 <= a < 0x80060000):
                continue
            block = i // 64
            if block not in cache:
                cache[block] = find(u, e, block * 64 + 32, 32, 32)
            j, s, _ = cache[block]
            k = j + (i - (block * 64 + 32))
            if s > 0.85 and k in eu_ and skel(e[k]) == skel(u[i]):
                pairs.setdefault(a, {}).setdefault(eu_[k], 0)
                pairs[a][eu_[k]] += 1
    print("globals (usa -> eu, votes):")
    for a in (0x800484E8, 0x8004AF78, 0x800484E8 + 0x34, 0x8004AC18, 0x8004AC2C, 0x8004AC24, 0x8004ABF4, 0x800553F0,
              0x800553F4, 0x80044744, 0x8005C448, 0x8004AB2C):
        if a in pairs:
            print(f"   {a:08x} -> " + ", ".join(f"{k:08x} x{v}" for k, v in sorted(pairs[a].items(), key=lambda t: -t[1])[:3]))
    deltas = {}
    for a, m in pairs.items():
        k = max(m, key=m.get)
        deltas.setdefault(k - a, []).append(a)
    print("delta histogram:", {hex(d): (len(v), hex(min(v)), hex(max(v))) for d, v in sorted(deltas.items()) if len(v) > 2})
