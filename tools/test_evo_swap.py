"""Simulates the equipped-digivolution swap routine with the game's functions replaced by test doubles.

usage: python test_evo_swap.py
Uses the real Kotemon data seen in a save (learned values and equipped list).
"""
import os, struct, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
sys.path.insert(0, os.path.join(here, "..", "patches"))
from mipsim import CPU
import patch_evo_swap as P

code, hook, labels = P.build()
assert hook[0] >> 26 == 3 and ((hook[0] & 0x3FFFFFF) << 2 | 0x80000000) == P.CAVE and hook[1] == P.HOOK_ORIG[0]
assert len(code) <= P.CAVE_SIZE and P.CAVE + len(code) <= 0x8009AC48, "routine must stay inside the last sector of STSTATUS"
print("hook words ok; routine", len(code), "bytes of", P.CAVE_SIZE, "free")

S1, OBJ, CTX = 0x8004AF78, 0x80107A70, 0x80107C00
GAME = 0x800484E8
LEARNED = [386, 5, 259, 12, 389, 27, 213, 196, 26, 150, 392, 260, 374, 254, 267]      # Kotemon records 0..14
BUTTON = {"R1": 11, "L1": 10, "X": 14}
MOCK = {"pad": 0x90000010, "shift": 0x90000020, "rookie": 0x90000030, "commit": 0x90000040, "sound": 0x90000050}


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
    cpu = CPU(images={P.CAVE: code}, hooks=hooks)
    cpu.set_word(S1 + 1012, MOCK["pad"]); cpu.set_word(S1 + 1032, MOCK["shift"])
    cpu.set_word(GAME + 9996, MOCK["rookie"]); cpu.set_word(0x8004AC18, MOCK["commit"]); cpu.set_word(0x800553F0, MOCK["sound"])
    for i, v in enumerate(learned):
        cpu.set_half(GAME + 0x7B8 + rookie * 988 + 20 * i, v)
    for i in range(3):
        cpu.set_half(OBJ + 116 + 2 * i, equipped[i]); cpu.set_half(GAME + 0x7B0 + rookie * 988 + 2 * i, equipped[i])
    cpu.set_word(OBJ + 92, slot)
    cpu.set_word(OBJ + 124, count if count is not None else sum(1 for v in equipped if v >= 4))
    cpu.set_word(OBJ + 112, 0x1234)
    cpu.r[17], cpu.r[18], cpu.r[20] = S1, OBJ, CTX
    cpu.r[16], cpu.r[19], cpu.r[21], cpu.r[22], cpu.r[23] = 0x11, 0x33, 0x55, 0x66, 0x77    # callee-saved sentinels
    cpu.r[29] = 0x801FFF00
    return cpu, state


def work(cpu): return [cpu.load(OBJ + 116 + 2 * i, 2, True) for i in range(3)]
def saved(cpu, rookie=0): return [cpu.load(GAME + 0x7B0 + rookie * 988 + 2 * i, 2, True) for i in range(3)]


def run(equipped, slot, pressed, **kw):
    cpu, st = make(equipped, slot, pressed, **kw)
    cpu.run(P.CAVE)
    assert [cpu.r[i] for i in (17, 18, 20)] == [S1, OBJ, CTX], "s1/s2/s4 must be preserved"
    assert [cpu.r[i] for i in (16, 19, 21, 22, 23)] == [0x11, 0x33, 0x55, 0x66, 0x77], "callee-saved registers must be restored"
    assert cpu.r[29] == 0x801FFF00, "stack must be balanced"
    assert cpu.r[2] == MOCK["pad"], "v0 must hold what the replaced 'lw v0,1012(s1)' loaded"
    return cpu, st


E = [260, 374, 267]
# nothing pressed, or X pressed: nothing changes
for pressed in ([], ["X"]):
    cpu, st = run(E, 1, pressed)
    assert work(cpu) == E and saved(cpu) == E and not st["log"]
# R1 on slot 2 (267 = record 14) -> wraps to record 0 (386)
cpu, st = run(E, 2, ["R1"])
assert work(cpu) == [260, 374, 386] and saved(cpu) == [260, 374, 386], (work(cpu), saved(cpu))
kinds = [x[0] for x in st["log"]]
assert kinds == ["commit", "redraw", "detail", "sound"], kinds
assert st["log"][0][1:] == (0, OBJ + 116) and st["log"][1][1:] == (OBJ, CTX, 1) and st["log"][2][1:] == (OBJ, CTX, 1)
# R1 on slot 0 (260 = record 11): record 12 (374) is equipped in slot 1 -> skipped; record 13 (254) is chosen
cpu, st = run(E, 0, ["R1"])
assert work(cpu) == [254, 374, 267] and saved(cpu) == [254, 374, 267], work(cpu)
# L1 on slot 0 (260 = record 11): previous record 10 (392)
cpu, st = run(E, 0, ["L1"])
assert work(cpu)[0] == 392 and saved(cpu)[0] == 392
# L1 on slot 1 (374 = record 12): previous is record 11 = 260 (equipped in slot 0) -> skipped -> record 10 (392)
cpu, st = run(E, 1, ["L1"])
assert work(cpu) == [260, 392, 267], work(cpu)
# L1 at the very first record wraps to the last learned one
cpu, st = run([386, 374, 267], 0, ["L1"])
assert work(cpu)[0] == 267 or work(cpu)[0] not in (374, 267), work(cpu)       # 267 is equipped, so it must be skipped
assert work(cpu)[0] == 254, work(cpu)
# only three learned digivolutions and all equipped: no candidate, nothing changes
cpu, st = run(E, 0, ["R1"], learned=[260, 374, 267])
assert work(cpu) == E and saved(cpu) == E and not st["log"]
# slot beyond the equipped count is ignored
cpu, st = run([260, 374, -1], 2, ["R1"], count=2)
assert work(cpu) == [260, 374, -1] and not st["log"]
# a different rookie index uses its own records
cpu, st = run(E, 2, ["R1"], rookie=2)
assert work(cpu) == [260, 374, 386] and saved(cpu, 2) == [260, 374, 386], (work(cpu), saved(cpu, 2))
print("OK: 10 scenarios (no press, X, wrap, skip equipped, L1 wrap, no candidate, empty slot, other rookie)")
