"""Legendary Gym (North Sector): training never fails, gives the highest gain and lowers no stat. European version only.

usage: python patch_gym_training.py "input.bin" "output.bin"

STGTRAIN rolls once per try (success if chance >= rand % 100) and each gain is base + rand % range. Inside the two
Legendary Gym stages the chance passed to the trainee becomes 100 (normal and bonus tries) and the random number used
for a gain becomes range - 1. The game skips a stat loss when rand & 1; that roll is forced there, so nothing is
lowered. Other gyms are unchanged.
"""
import os, struct, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from mips import assemble

BASE, LBA, SIZE, SECTORS = 0x80082CB0, 847, 42584, 21           # STGTRAIN.PRO
CAVE = BASE + SIZE                                              # padding of its last sector
AREA = 0x80048D68                                               # word 0 = field stage the player is in
GYMS = (0x267, 0x2CF)                                           # WSTAG720 (Asuka), WSTAG721 (Amaterasu)
GAIN_CALLS = (0x80086264, 0x80086530, 0x80086660)               # RNG calls: stat, resistance, max HP/MP
CHANCE_CALLS = (0x8008719C, 0x80087DC0, 0x80087DE4)             # setChance: normal, repeated bonus, bonus
LOSS_CALL = 0x80086320                                          # RNG call that decides a stat loss
JALR_V0 = 0x0040F809


def lines_check(hit):
    lo = AREA & 0xFFFF
    return ["lui t0, %d" % ((AREA + 0x8000) >> 16),
            "lw t0, %d(t0)" % (lo - 0x10000 if lo & 0x8000 else lo),
            "addiu t1, zero, %d" % GYMS[0],
            "beq t0, t1, %s" % hit,
            "addiu t1, zero, %d" % GYMS[1],                     # delay slot
            "beq t0, t1, %s" % hit,
            "nop",
            "jr v0",                                            # elsewhere: the original call, untouched
            "nop"]


def build():
    """(code, addresses of the gain, chance and no-loss routines)"""
    asm = lambda lines, at: assemble("\n".join(lines), at)[0]
    gain = asm(lines_check("hit") + ["hit:", "lw v0, 4(s0)",              # s0 = the {base, range} entry
                                     "nop", "jr ra", "addiu v0, v0, -1"], CAVE)
    chance_at = CAVE + len(gain)
    chance = asm(lines_check("hit") + ["hit:", "jr v0", "addiu a1, zero, 100"], chance_at)
    loss_at = chance_at + len(chance)
    loss = asm(lines_check("hit") + ["hit:", "jr ra", "addiu v0, zero, 1"], loss_at)   # odd number: no loss
    return gain + chance + loss, CAVE, chance_at, loss_at


def raw(off):
    return (LBA + off // 2048) * 2352 + 24 + off % 2048


def main():
    src, dst = sys.argv[1], sys.argv[2]
    assert os.path.abspath(src) != os.path.abspath(dst), "output must differ from the input"
    code, gain_at, chance_at, loss_at = build()
    assert SIZE + len(code) <= SECTORS * 2048 and SIZE % 2048 + len(code) <= 2048
    jal = lambda a: struct.pack("<I", 0x0C000000 | (a >> 2 & 0x3FFFFFF))
    plan = [(CAVE, bytes(len(code)), code)]
    plan += [(at, struct.pack("<I", JALR_V0), jal(gain_at)) for at in GAIN_CALLS]
    plan += [(at, struct.pack("<I", JALR_V0), jal(chance_at)) for at in CHANCE_CALLS]
    plan.append((LOSS_CALL, struct.pack("<I", JALR_V0), jal(loss_at)))
    with open(src, "rb") as f:
        for ram, old, _ in plan:
            f.seek(raw(ram - BASE))
            assert f.read(len(old)) == old, f"unexpected bytes at {ram:#x}; nothing written"
    with open(src, "rb") as f, open(dst, "wb") as g:
        while chunk := f.read(1 << 24):
            g.write(chunk)
    with open(dst, "r+b") as g:
        for ram, _, new in plan:
            g.seek(raw(ram - BASE))
            g.write(new)
    print(f"OK: Legendary Gym training, {len(code)} bytes at {CAVE:#x}, {len(plan) - 1} calls redirected")


if __name__ == "__main__":
    main()
