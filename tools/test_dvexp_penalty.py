"""Runs STFGTREP_getDigimonExp from a disc image, original and patched, against the documented formulas.

usage: python test_dvexp_penalty.py "original.bin" "patched.bin"
"""
import os, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
sys.path.insert(0, os.path.join(here, "..", "patches"))
from mips import Disc
from mipsim import CPU
import patch_dvexp_penalty as P
if "--eu" in sys.argv:                                  # same checks with the European addresses
    sys.argv.remove('--eu')
    import europe
    europe.apply()

STATS, DIGI = 0x80100000, 0x80101000
MOCK = {"stats": 0x90000010, "digimon": 0x90000020, "entry": 0x90000030}


def game(image, partner_level, skill_level, exp_level, reward, used):
    def f_stats(c): c.r[2] = STATS
    def f_digimon(c): c.r[2] = DIGI
    def f_entry(c): c.store(c.r[6] + 2, skill_level, 1)          # entry.level at +2
    cpu = CPU(images={P.BASE: image}, hooks={MOCK["stats"]: f_stats, MOCK["digimon"]: f_digimon, MOCK["entry"]: f_entry})
    cpu.set_word(P.STATS_PTR, MOCK["stats"]); cpu.set_word(P.DIGIMON_PTR, MOCK["digimon"]); cpu.set_word(P.ENTRY_PTR, MOCK["entry"])
    cpu.set_half(STATS + 28, partner_level)
    cpu.store(DIGI + 60, exp_level, 1)
    cpu.r[29] = 0x801FFF00
    cpu.r[16], cpu.r[17], cpu.r[18], cpu.r[19] = 0x11, 0x22, 0x33, 0x44
    cpu.r[4], cpu.r[5], cpu.r[6], cpu.r[7] = 0, 260, reward, used
    cpu.run(P.FUNC)
    assert cpu.r[16:20] == [0x11, 0x22, 0x33, 0x44] and cpu.r[29] == 0x801FFF00, "registers/stack not restored"
    return cpu.r[2]


def original_formula(level, skill, exp_level, reward, used):
    n = reward * 10 // level if level < 51 else reward // 5
    share = n if used in (0, 1) else n * 6 // 10 if used == 2 else n // used
    if share <= 0: return 1
    return min(share, 10 if skill < exp_level else 50)


def patched_formula(level, skill, exp_level, reward, used):
    n = reward * 10 // min(level, 10)
    share = n if used in (0, 1) else n * 6 // 10 if used == 2 else n // used
    share = min(max(share, 1), 10)
    return share if skill < exp_level else share * 5


def needed_total(skill, exp_level):
    """Cumulative experience to leave `skill` (STFGTREP_addDigimonExp)."""
    return skill * 10 if exp_level >= skill + 1 else (exp_level - 1) * 10 + (skill - exp_level + 1) * 50


if __name__ == "__main__":
    orig_disc, new_disc = Disc(sys.argv[1]), Disc(sys.argv[2])
    orig, new = orig_disc.read(P.LBA, P.SIZE), new_disc.read(P.LBA, P.SIZE)
    shared = orig[P.DV_COUNT - P.BASE:P.DV_COUNT + 4 - P.BASE] != bytes.fromhex("2188e000")   # XP share zeroes "used"
    print("input has the XP share patch:", shared)
    cases = worse = 0
    for level in (1, 5, 9, 10, 11, 25, 43, 50, 51, 70, 99):
        for skill, exp_level in ((1, 60), (59, 60), (60, 60), (89, 90), (90, 90), (98, 80), (50, 100)):
            for reward in (0, 1, 12, 14, 47):
                for used in (1, 2, 3, 9):
                    u = 0 if shared else used
                    o = game(orig, level, skill, exp_level, reward, used)
                    p = game(new, level, skill, exp_level, reward, used)
                    assert o == original_formula(level, skill, exp_level, reward, u), ("original", level, skill, exp_level, reward, used, o)
                    assert p == patched_formula(level, skill, exp_level, reward, u), ("patched", level, skill, exp_level, reward, used, p)
                    worse += p < o
                    cases += 1
    print(f"{cases} cases: original matches the decompiled formula, patched matches the new one; lower than before: {worse}")
    assert worse == 0
    # one skill level per battle for every real reward, any partner level, any form level
    for exp_level in (60, 80, 90, 95, 100):
        total, skill, battles = 0, 1, 0
        while skill < 99:
            total += game(new, 99, skill, exp_level, 12, 1)
            battles += 1
            gained = 0
            while skill < 99 and total >= needed_total(skill, exp_level):
                skill += 1
                gained += 1
            assert gained == 1, ("levels in one battle", gained, skill, exp_level)
        assert battles == 98
    print("skill 1 -> 99 takes 98 battles for every form (one level each), even with a level-99 partner and the smallest reward")
    print("OK")
