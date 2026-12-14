"""Removes the two digivolution skill-experience (DVEXP) penalties (Digimon World 3, USA).

usage: python patch_dvexp_penalty.py "input.bin" "output.bin"

In STFGTREP_getDigimonExp (0x80086010, battle report overlay; name from ReGame-Labs/dw3_decomp) the game gives
    n = reward * 10 / partnerLevel          (reward / 5 above level 50)
    share = min(n, 10)  while the form's level is below its "expLevel" (a skill level then costs 10)
    share = min(n, 50)  after it (a skill level then costs 50)
so forms level more and more slowly on a strong Digimon and past their expLevel.

After the patch:
    n = reward * 10 / min(partnerLevel, 10)  (never lower than before)
    share = min(n, 10)                        below expLevel
    share = min(n, 10) * 5                    past it
The cost table itself is untouched, so saved skill experience stays consistent (and the save still works on an
unpatched disc). Every battle reward is >= 12, so each form used gains the game's maximum of one skill level per
battle. Character level and character EXP are not changed. Works with or without patch_xp_share.py (the "number of
forms used" divisor, which that patch removes, is left as it is).
"""
import os, struct, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from mips import assemble

BASE, LBA, SIZE = 0x80082448, 789, 25932          # STFGTREP.PRO
FUNC, FUNC_END = 0x80086010, 0x80086174

DIVISOR_AT = 0x8008604C
DIVISOR_ORIG = """8444001c 00000000 28820033 10400005 00031840 0064001a 00002012 08021823 00000000
                  3c026666 34426667 02020018 001017c3 00004010 00081843 00622023"""
DIVISOR_NEW = """
    lh    a0,28(v0)          # partner level
    nop
    slti  v0,a0,11
    bnez  v0,keep
    sll   v1,v1,1            # reward * 10
    li    a0,10              # the divisor stops growing at level 10
keep:
    div   v1,a0
    mflo  a0
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
"""
CAP_AT = 0x8008610C
DV_COUNT = 0x80086040          # instruction patch_xp_share changes
STATS_PTR, DIGIMON_PTR, ENTRY_PTR = 0x8004AC2C, 0x8005C448, 0x8004AC24
CAP_NEW = """
    bgtz  s0,have
    nop
    li    s0,1
    nop
have:
    lb    v0,18(sp)          # skill level of this form
    lbu   v1,60(s1)          # its expLevel
    slti  a0,s0,11
    bnez  a0,capped
    nop
    li    s0,10
capped:
    slt   v0,v0,v1
    bnez  v0,done
    nop
    sll   v0,s0,2            # past expLevel a level costs 50: give 5 times as much
    addu  s0,v0,s0
    nop
    nop
    nop
done:
    addu  v0,s0,zero
"""


def words(text):
    return b"".join(struct.pack("<I", int(w, 16)) for w in text.split())


def raw(ram):
    off = ram - BASE
    return (LBA + off // 2048) * 2352 + 24 + off % 2048


def pieces(ram, data):
    while data:
        r = raw(ram)
        n = min(len(data), 2048 - (r - 24) % 2352)
        yield r, data[:n]
        data, ram = data[n:], ram + n


def build():
    """[(ram address, new bytes, original bytes or None)]"""
    divisor, _ = assemble(DIVISOR_NEW, DIVISOR_AT)
    cap, _ = assemble(CAP_NEW, CAP_AT)
    orig_div = words(DIVISOR_ORIG)
    assert len(divisor) == len(orig_div)
    assert len(cap) == len(words(CAP_ORIG)), "must end right before the epilogue"
    return [(DIVISOR_AT, divisor, orig_div), (CAP_AT, cap, None)]


CAP_ORIG = """1e000003 00000000 08021855 24100001 83a20012 9223003c 00000000 0043102a 10400005 2a02000b
              14400008 02001021 08021855 2410000a 2a020033 14400003 02001021 24100032 02001021"""


def main():
    src, dst = sys.argv[1], sys.argv[2]
    assert os.path.abspath(src) != os.path.abspath(dst), "output must differ from the input"
    plan = [(a, new, orig if orig is not None else words(CAP_ORIG)) for a, new, orig in build()]
    with open(src, "rb") as f:
        for ram, new, orig in plan:
            assert len(new) == len(orig)
            for r, piece in pieces(ram, orig):
                f.seek(r)
                got = f.read(len(piece))
                assert got == piece, f"bytes at {ram:#x} are not the expected USA code; nothing written"
    with open(src, "rb") as f, open(dst, "wb") as g:
        while chunk := f.read(1 << 24):
            g.write(chunk)
    with open(dst, "r+b") as g:
        for ram, new, orig in plan:
            for r, piece in pieces(ram, new):
                g.seek(r)
                g.write(piece)
    a, b = open(src, "rb").read(), bytearray(open(dst, "rb").read())
    for ram, new, orig in plan:
        for r, piece in pieces(ram, new):
            assert b[r:r + len(piece)] == piece
            b[r:r + len(piece)] = a[r:r + len(piece)]
    assert bytes(b) == a, "unexpected differences"
    print("OK: only the two blocks of STFGTREP_getDigimonExp differ from the input")


if __name__ == "__main__":
    main()
