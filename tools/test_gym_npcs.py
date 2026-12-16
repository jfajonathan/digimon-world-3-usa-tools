"""Runs the patched gym setup functions in the simulator and walks the tables they register.

usage: python test_gym_npcs.py "patched_eu.bin"
"""
import os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "patches"))
import patch_gym_npcs as G
from mipsim import CPU

FIELD = 0x80099D80
for number, (lba, size, _, count, entry) in G.STAGES.items():
    with open(sys.argv[1], "rb") as f:
        image = G.read(f, lba, 0, size + (-size % 2048))
    nothing = lambda cpu: None
    cpu = CPU(images={G.BASE: image}, hooks={0x80099000: nothing, 0x80099100: nothing})
    cpu.r[29] = 0x801FFF00
    cpu.set_word(0x8009B6C4 + 0x40, 0x80099000)          # the two engine calls made by the setup function
    cpu.set_word(0x8009B6C4 + 0x50, 0x80099100)
    cpu.set_word(0x8005CCA8, 0x10)
    cpu.run(G.SETUP)
    state = lambda off: cpu.word(FIELD + off)
    half = lambda a: cpu.load(a, 2, True)

    actors, p = [], state(0x4C)
    while cpu.word(p):
        actors.append(cpu.word(p))
        p += 4
    assert len(actors) == count + 2
    inn, save = actors[-2:]
    for actor, cid, slot, pos, action in ((inn, 0x14, G.IMAGES[number][1][0], G.INN_POS, 0x7A1E),
                                          (save, 0x15, G.IMAGES[number][1][1], G.SAVE_POS, 0x9001)):
        assert cpu.word(actor) == 0 and [half(actor + 8 + 2 * i) for i in range(5)] == [cid, slot, *pos, 7]
        talk = cpu.word(actor + 4)
        assert cpu.word(talk) == 0 and cpu.word(talk + 8) == entry
        actions = cpu.word(talk + 4)
        assert half(actions) & 0xFFFF == action and half(actions + 4) == -1
    for slot in G.IMAGES[number][1]:                     # both sprites must have a sane video-memory entry
        e = [half(state(0x28) + 16 * slot + 2 * i) for i in range(8)]
        assert e[0] in (0x140, 0x180, 0x200) and e[1] == 0x100 and 0x140 <= e[2] < 0x400 and 0x100 <= e[3] < 0x200, e
        assert e[5] == e[3] - 0x100 and 0x1F0 <= e[7] < 0x200, e
    events = state(0x24)
    assert cpu.word(events) == 1200 and cpu.word(events + 8) == G.SAVE_EVENT_TEXT
    assert cpu.load(events + 20, 4) == 0xFFFFFFFF
    script = cpu.word(events + 4)
    assert [half(script + 2 * i) for i in range(4)] == [0x100, 0x15, *G.SAVE_POS]
    words = [half(script + 2 * i) & 0xFFFF for i in range(48)]
    assert 0x102 not in words, "the save scene must not walk the player"
    assert cpu.r[29] == 0x801FFF00, "stack not restored"
    print(f"WSTAG{number}: OK ({len(actors)} actors, inn action, save event)")
