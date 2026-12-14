"""Simulates the equipped-digivolution swap routine with the game's functions replaced by test doubles.

usage: python test_evo_swap.py
Uses the real Kotemon data seen in a save (learned values and equipped list). Runs the same scenarios with the routine
placed in the original padding (0x8009AA0C) and in the extra sectors (0x8009AC48).
"""
import os, struct, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
sys.path.insert(0, os.path.join(here, "..", "patches"))
from mipsim import CPU
import patch_evo_swap as P
if "--eu" in sys.argv:                                  # same checks with the European addresses
    sys.argv.remove('--eu')
    import europe
    europe.apply()

S1, OBJ, CTX = P.PAD_TABLE, 0x80107A70, 0x80107C00
GAME = P.GAME
OBJ_R, TMP_R = int(P.OBJ_REG[1]) + 16, int(P.TMP_REG[1]) + 16
LEARNED = [386, 5, 259, 12, 389, 27, 213, 196, 26, 150, 392, 260, 374, 254, 267]      # Kotemon records 0..14
BUTTON = {"R1": 11, "L1": 10, "X": 14}
MOCK = {"pad": 0x90000010, "shift": 0x90000020, "rookie": 0x90000030, "commit": 0x90000040, "sound": 0x90000050}


def suite(cave, room):
    code, hook, labels = P.build(cave)
    assert hook[0] >> 26 == 3 and ((hook[0] & 0x3FFFFFF) << 2 | 0x80000000) == cave and hook[1] == P.HOOK_ORIG[0]
    assert len(code) <= room, f"routine is {len(code)} bytes, room is {room}"
    print(f"cave {cave:#x}: hook words ok; routine {len(code)} bytes of {room}")

    def make(equipped, slot, pressed, rookie=0, learned=LEARNED, count=None):
        state = {"pad": sum(1 << BUTTON[b] for b in pressed), "log": []}
        def f_pad(c): c.r[2] = state["pad"]
        def f_shift(c): c.r[2] = c.r[5]                          # button index -> bit position
        def f_rookie(c): c.r[2] = rookie
        def f_commit(c):
            rk, arr = c.r[4], c.r[5]
            vals = [c.load(arr + 2 * i, 2, True) for i in range(3)]
            recs = [c.load(GAME + 0x7B8 + rk * 988 + 20 * i, 2, True) for i in range(44)]
            for i, v in enumerate(vals):
                c.set_half(GAME + 0x7B0 + rk * 988 + 2 * i, v if v in recs and v >= 3 else -1)
            state["log"].append(("commit", rk, arr))
        hooks = {MOCK["pad"]: f_pad, MOCK["shift"]: f_shift, MOCK["rookie"]: f_rookie, MOCK["commit"]: f_commit,
                 MOCK["sound"]: lambda c: state["log"].append(("sound",)),
                 P.REDRAW: lambda c: state["log"].append(("redraw", c.r[4], c.r[5], c.r[6])),
                 P.DETAIL: lambda c: state["log"].append(("detail", c.r[4], c.r[5], c.r[6]))}
        cpu = CPU(images={cave: code}, hooks=hooks)
        cpu.set_word(S1 + 1012, MOCK["pad"]); cpu.set_word(S1 + 1032, MOCK["shift"])
        cpu.set_word(GAME + P.ROOKIE_PTR_OFF, MOCK["rookie"]); cpu.set_word(P.COMMIT_PTR, MOCK["commit"]); cpu.set_word(P.SOUND_PTR, MOCK["sound"])
        for i, v in enumerate(learned):
            cpu.set_half(GAME + 0x7B8 + rookie * 988 + 20 * i, v)
        for i in range(3):
            cpu.set_half(OBJ + 116 + 2 * i, equipped[i]); cpu.set_half(GAME + 0x7B0 + rookie * 988 + 2 * i, equipped[i])
        cpu.set_word(OBJ + 92, slot)
        cpu.set_word(OBJ + 124, count if count is not None else sum(1 for v in equipped if v >= 4))
        cpu.set_word(OBJ + 112, 0x1234)
        cpu.r[17], cpu.r[OBJ_R], cpu.r[20] = S1, OBJ, CTX
        cpu.r[16], cpu.r[TMP_R], cpu.r[21], cpu.r[22], cpu.r[23] = 0x11, 0x33, 0x55, 0x66, 0x77    # callee-saved sentinels
        cpu.r[29] = 0x801FFF00
        return cpu, state

    def work(cpu): return [cpu.load(OBJ + 116 + 2 * i, 2, True) for i in range(3)]
    def saved(cpu, rookie=0): return [cpu.load(GAME + 0x7B0 + rookie * 988 + 2 * i, 2, True) for i in range(3)]

    def run(equipped, slot, pressed, **kw):
        cpu, st = make(equipped, slot, pressed, **kw)
        cpu.run(cave)
        assert [cpu.r[i] for i in (17, OBJ_R, 20)] == [S1, OBJ, CTX], "s1/object/s4 must be preserved"
        assert [cpu.r[i] for i in (16, TMP_R, 21, 22, 23)] == [0x11, 0x33, 0x55, 0x66, 0x77], "callee-saved registers must be restored"
        assert cpu.r[29] == 0x801FFF00, "stack must be balanced"
        assert cpu.r[2] == MOCK["pad"], "v0 must hold what the replaced 'lw v0,1012(s1)' loaded"
        return cpu, st

    E = [260, 374, 267]
    for pressed in ([], ["X"]):                                   # nothing pressed, or X: nothing changes
        cpu, st = run(E, 1, pressed)
        assert work(cpu) == E and saved(cpu) == E and not st["log"]
    cpu, st = run(E, 2, ["R1"])                                   # 267 = record 14 -> wraps to record 0 (386)
    assert work(cpu) == [260, 374, 386] and saved(cpu) == [260, 374, 386], (work(cpu), saved(cpu))
    kinds = [x[0] for x in st["log"]]
    assert kinds == ["commit", "redraw", "detail", "sound"], kinds
    assert st["log"][0][1:] == (0, OBJ + 116) and st["log"][1][1:] == (OBJ, CTX, 1) and st["log"][2][1:] == (OBJ, CTX, 1)
    cpu, st = run(E, 0, ["R1"])                                   # record 12 (374) is equipped in slot 1 -> skipped; 254 chosen
    assert work(cpu) == [254, 374, 267] and saved(cpu) == [254, 374, 267], work(cpu)
    cpu, st = run(E, 0, ["L1"])                                   # previous of record 11 is record 10 (392)
    assert work(cpu)[0] == 392 and saved(cpu)[0] == 392
    cpu, st = run(E, 1, ["L1"])                                   # previous is 260 (equipped in slot 0) -> skipped -> 392
    assert work(cpu) == [260, 392, 267], work(cpu)
    cpu, st = run([386, 374, 267], 0, ["L1"])                     # wraps to the end; 267 is equipped -> skipped -> 254
    assert work(cpu)[0] == 254, work(cpu)
    cpu, st = run(E, 0, ["R1"], learned=[260, 374, 267])          # all learned are equipped: nothing changes
    assert work(cpu) == E and saved(cpu) == E and not st["log"]
    cpu, st = run([260, 374, -1], 2, ["R1"], count=2)             # slot beyond the equipped count is ignored
    assert work(cpu) == [260, 374, -1] and not st["log"]
    cpu, st = run(E, 2, ["R1"], rookie=2)                         # another rookie index uses its own records
    assert work(cpu) == [260, 374, 386] and saved(cpu, 2) == [260, 374, 386], (work(cpu), saved(cpu, 2))
    print("   OK: 10 scenarios (no press, X, wrap, skip equipped, L1 wrap, no candidate, empty slot, other rookie)")


suite(P.CAVE, P.CAVE_SIZE)                  # original layout: padding of the last sector
if P.OBJ_REG == "s2":
    suite(P.EXT_CAVE, 4 * 2048)             # extended overlay: first extra sector
print("OK")
