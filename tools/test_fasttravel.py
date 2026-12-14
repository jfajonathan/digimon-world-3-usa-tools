"""Simulates the fast-travel routines as written in a patched image.

usage: python test_fasttravel.py "patched.bin"

Covers the X routine against the destination table and, on an extended image, the Square server toggle end to end:
the game's own icon-filling function (run from the image) is called with a mocked "visited" flag check.
"""
import os, struct, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
sys.path.insert(0, os.path.join(here, "..", "patches"))
from mips import Disc
from mipsim import CPU
import overlay_loc as L
import patch_fast_travel as P
if "--eu" in sys.argv:                                  # same checks with the European addresses
    sys.argv.remove('--eu')
    import europe
    europe.apply()

disc = Disc(sys.argv[1])
lba, cnt = L.location(sys.argv[1])
image = disc.read(lba, cnt * 2048)                      # whole sectors, as the game loads them
extended = P.FORCE_TOGGLE or cnt > P.SECTORS
print(f"STSTATUS at LBA {lba}, {cnt} sectors ({'extended: toggle tested' if extended else 'original layout'})")

hook = struct.unpack_from("<2I", image, P.HOOK - P.BASE)
assert hook[0] >> 26 == 3 and ((hook[0] & 0x3FFFFFF) << 2 | 0x80000000) == P.END and hook[1] == 0x02402021

OBJ = 0x80100000
MOCK = {"pad": 0x90000010, "shift": 0x90000020, "sound": 0x90000050, "visited": 0x90000060}
PAD_TABLE, FLAG_TABLE = P.PAD_TABLE, P.FLAG_TABLE


def cpu_for(state):
    def f_pad(c): c.r[2] = state.get("pad", 0)
    def f_shift(c): c.r[2] = c.r[5]                      # button index -> bit position
    def f_sound(c): state.setdefault("log", []).append("sound")
    def f_visited(c): c.r[2] = 1 if (c.r[4] & 0xFF) in state.get("visited", set()) else 0
    cpu = CPU(images={P.BASE: image}, hooks={MOCK["pad"]: f_pad, MOCK["shift"]: f_shift, MOCK["sound"]: f_sound,
                                             MOCK["visited"]: f_visited})
    cpu.set_word(PAD_TABLE + 1012, MOCK["pad"]); cpu.set_word(PAD_TABLE + 1032, MOCK["shift"])
    cpu.set_word(P.SOUND_PTR, MOCK["sound"]); cpu.set_word(FLAG_TABLE + 16, MOCK["visited"])
    cpu.r[29] = 0x801FFF00
    return cpu


def flags(cpu): return [cpu.word(OBJ + P.OBJ_FLAGS + 4 * i) for i in range(46)]


def press_x(loc, unlocked, cur_stage, toggle=0, hovering=True):
    cpu = cpu_for({})
    cpu.set_word(OBJ + P.OBJ_HOVER, 1 if hovering else 0); cpu.set_word(OBJ + P.OBJ_ICON, loc)
    cpu.set_word(P.STRUCT, cur_stage); cpu.set_word(P.STRUCT + 4, 0x1111); cpu.set_word(P.STRUCT + 8, 0x2222)
    cpu.set_word(OBJ + 12, 0)
    for i in range(46):
        cpu.set_word(OBJ + P.OBJ_FLAGS + 4 * i, 1 if (i + 1) in unlocked else 0)
    if extended:
        cpu.store(P.TOGGLE, toggle, 1)
    cpu.r[4] = OBJ
    cpu.run(P.END)
    return (cpu.word(P.STRUCT) & 0xFFFF, cpu.word(P.STRUCT + 4), cpu.word(P.STRUCT + 8), cpu.word(OBJ + 12))


bad = 0
for loc, stage, alt, x, z in P.TABLE:
    for cur in (0x202, 0x2A0):
        for toggle in ((0, 1) if extended else (0,)):
            second = (cur >= 0x270) ^ bool(toggle)
            got = press_x(loc, {loc}, cur, toggle)
            want = (alt if second else stage, x, z, 3)
            if got != want:
                bad += 1
                print("MISMATCH", loc, hex(cur), toggle, [hex(v) for v in got], [hex(v) for v in want])
print(f"46 locations x 2 servers x {2 if extended else 1} view(s) checked, mismatches: {bad}")
assert bad == 0
assert press_x(0x14, set(), 0x202)[1:] == (0x1111, 0x2222, 3), "locked icon must not warp"
assert press_x(0x14, set(range(1, 47)), 0x202, hovering=False)[1] == 0x1111, "no icon must not warp"
for bad_id in (0, 47, 0xFFFF):
    assert press_x(bad_id, set(range(1, 47)), 0x202)[1] == 0x1111, f"id {bad_id} must not warp"
print("locked icon, no icon and bad ids leave the destination untouched")

if extended:
    # icon table inside the image: stage low byte -> icon index
    icon = lambda low: image[P.ICON_TABLE - P.BASE + low] & 0x7F
    visited = {0x00, 0x1D, 0x49, 0x70, 0x99, 0xB0}          # areas on both servers (stage = 0x200 + low byte)

    def square(cur_stage, pad, toggle_before, flags_before=None):
        state = {"pad": pad, "visited": visited}
        cpu = cpu_for(state)
        cpu.set_word(P.STRUCT, cur_stage)
        cpu.store(P.TOGGLE, toggle_before, 1)
        cpu.set_word(OBJ + P.OBJ_HOVER, 1)
        for i in range(46):
            cpu.set_word(OBJ + P.OBJ_FLAGS + 4 * i, 1 if flags_before is None else flags_before[i])
        cpu.r[18] = OBJ                                    # s2 = map object
        cpu.r[16] = 0xBAD                                  # s0 gets rebuilt by the routine
        cpu.r[31] = 0
        cpu.run(P.SQ_ADDR, ra=0xDEAD0000)
        assert cpu.r[16] == PAD_TABLE and cpu.r[29] == 0x801FFF00, "s0 must be the pad table and the stack balanced"
        return cpu, state

    cpu, st = square(0x202, 0, 0)                            # nothing pressed
    assert cpu.load(P.TOGGLE, 1) == 0 and flags(cpu) == [1] * 46 and cpu.word(OBJ + P.OBJ_HOVER) == 1 and "log" not in st
    for cur, second_now in ((0x202, False), (0x2A0, True)):
        for before in (0, 1):
            cpu, st = square(cur, 1 << 15, before)            # Square
            after = before ^ 1
            view_second = second_now ^ bool(after)
            lows = [v for v in visited if (v >= 0x70) == view_second]
            want = [1 if i in {icon(v) for v in lows} else 0 for i in range(46)]
            assert cpu.load(P.TOGGLE, 1) == after
            assert flags(cpu) == want, (hex(cur), before, [i + 1 for i, f in enumerate(flags(cpu)) if f])
            assert cpu.word(OBJ + P.OBJ_HOVER) == 0 and st["log"] == ["sound"]
    print("Square: toggles the view and refills the icons with the game's own function; only visited areas of the viewed server")

    # end to end: in the first server, press Square, then X on an icon that exists on the second server only
    state = {"pad": 1 << 15, "visited": {0x99}}            # one area visited, on the second server (stage 0x299)
    cpu = cpu_for(state)
    cpu.set_word(P.STRUCT, 0x202)
    cpu.r[18] = OBJ
    cpu.run(P.SQ_ADDR)
    loc = icon(0x99) + 1
    entry = next(t for t in P.TABLE if t[0] == loc)
    assert flags(cpu)[loc - 1] == 1
    cpu.set_word(OBJ + P.OBJ_HOVER, 1); cpu.set_word(OBJ + P.OBJ_ICON, loc); cpu.r[4] = OBJ
    cpu.run(P.END)
    assert cpu.word(P.STRUCT) & 0xFFFF == entry[2] and entry[2] >= 0x270, "must warp to the second server's version"
    print(f"end to end: Square then X on icon {loc} warps to stage {entry[2]:#x} (second server)")
print("OK")
