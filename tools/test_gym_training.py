"""Runs the patched gain routines of STGTRAIN in the simulator, inside and outside the Legendary Gym.

usage: python test_gym_training.py "original_eu.bin" "patched_eu.bin"
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "patches"))
import patch_gym_training as G
from mips import Disc
from mipsim import CPU

FUNCS = (("stat", 0x800861BC, range(1, 6)), ("resistance", 0x800863D4, range(8, 15)), ("max HP/MP", 0x800865A0, (15, 16)))
STATS, SESSION, SCREEN, RNG, GETSTATS = 0x80100000, 0x80101000, 0x80102000, 0x80001000, 0x80001100

images = {}
for name, path in (("old", sys.argv[1]), ("new", sys.argv[2])):
    disc = Disc(path)
    images[name] = {G.BASE: disc.read(G.LBA, G.SECTORS * 2048), 0x80010000: b"".join(disc.read(24 + i, 2048) for i in range(1, 450))}


def run(which, func, stat, training, intensity, bonus, area, roll):
    rng = lambda c: c.r.__setitem__(2, roll)
    stats = lambda c: c.r.__setitem__(2, STATS)
    cpu = CPU(images=images[which], hooks={RNG: rng, GETSTATS: stats})
    for a, v in ((0x8004DC0C, RNG), (0x8004B484, GETSTATS), (G.AREA, area), (SESSION + 92, 0), (SESSION + 96, training),
                 (SESSION + 216, bonus), (SESSION + 80, SCREEN), (SCREEN + 124, intensity)):
        cpu.set_word(a, v)
    for i in range(64):
        cpu.set_half(STATS + 2 * i, 50)
    cpu.r[4], cpu.r[5], cpu.r[29] = SESSION, stat, 0x801FFF00
    cpu.run(func)
    return cpu.r[2]                                       # the gain


for label, func, stats in FUNCS:
    cases = 0
    for stat in stats:
        for training in (1, 13):
            for intensity in range(3):
                for bonus in range(2):
                    args = (func, stat, training, intensity, bonus)
                    best = max(run("old", *args, 0x267, r) for r in range(12))
                    for roll in range(12):
                        for gym in G.GYMS:
                            assert run("new", *args, gym, roll) == best, (label, args, roll)
                        assert run("new", *args, 0x22F, roll) == run("old", *args, 0x22F, roll), (label, args, roll)
                        cases += 1
    print(f"{label}: OK ({cases} cases; best gain in the Legendary Gym, unchanged elsewhere)")

LOWER = 0x800862D0
for stat in range(1, 6):
    for intensity in range(3):
        for roll in range(12):
            args = (LOWER, stat, 1, intensity, 0)
            for gym in G.GYMS:
                assert run("new", *args, gym, roll) == 0, ("loss", args, roll)
            assert run("new", *args, 0x22F, roll) == run("old", *args, 0x22F, roll), ("loss", args, roll)
assert any(run("old", LOWER, 1, 1, 2, 0, 0x267, r) for r in range(12)), "the original never lowers: test is wrong"
print("stat loss: OK (none in the Legendary Gym, unchanged elsewhere)")

code, _, chance_at, _ = G.build()
for area, expected in ((0x267, 100), (0x2CF, 100), (0x22F, 50)):
    cpu = CPU(images=images["new"], hooks={RNG: lambda c: None})
    cpu.set_word(G.AREA, area)
    cpu.r[2], cpu.r[5] = RNG, 50
    cpu.run(chance_at)
    assert cpu.r[5] == expected, (hex(area), cpu.r[5])
print("chance: OK (100 in the Legendary Gym, unchanged elsewhere)")
