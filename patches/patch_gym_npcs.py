"""Adds an inn NPC and a save NPC to the Legendary Gym (North Sector) of both servers. European version only.

usage: python patch_gym_npcs.py "input.bin" "output.bin"

WSTAG720 is the Asuka gym and WSTAG721 the Amaterasu one. Everything is appended inside the free bytes of each stage
file's last sector (nothing moves on the disc):
  * a new actor list (the stage's own actors plus Gatomon, inn, and Guardromon, save, as in the Asuka inn);
  * their talk tables: the inn action 0x7A1E opens the inn, 0x9001 starts event 1200 (the save scene);
  * the save scene script, copied from the Asuka inn (WSTAG235) of the input disc and moved to the new position,
    plus an event table and a few instructions that register it (the gym has no events of its own).
The NPCs say a line the gym already has; the inn charges 1 per Digimon (the gym is not in the game's price list).
"""
import os, struct, sys

BASE = 0x800A5DE0                                   # stage overlays load here (Europe)
EVENTS_FIELD = 0x80099D80 + 0x24                    # FieldState.events (lui 0x800a / addiu -25216)
SETUP = 0x800A5E84                                  # the stage setup function
JR_RA_AT = 0x800A5F70                               # its "jr ra"
LIST_LUI_AT, LIST_ADDIU_AT = 0x800A5F18, 0x800A5F1C
TABLE_LUI_AT, TABLE_ADDIU_AT = 0x800A5EFC, 0x800A5F00                       # FieldState.images (ActorImage[])
IMAGE_TABLE = 0x800A61A4
# Where each sprite goes in video memory is given by the stage's ActorImage table (FieldActorEntry.image is the index).
# Amaterasu (721) has 12 entries, 10 and 11 unused. Asuka (720) has 15 with only 13 free, so it gets a 16th entry:
# tpage, texture position, u/v and palette, in an area its twin gym uses for sprites and no 720 entry touches.
IMAGES = {720: (15, (13, 15), [(0x140, 0x100, 0x150, 0x176, 0x40, 0x76, 0x170, 0x1FB)]),
          721: (12, (10, 11), [])}                  # entries in the table, slots (inn, save), entries to append
INN_LBA, INN_SCRIPT, INN_SCRIPT_END = 1034, 0x800A5F74, 0x800A5FE8          # WSTAG235
INN_POS, SAVE_POS = (119, 137), (272, 90)           # map coordinates, near the entrance
SAVE_EVENT, SAVE_EVENT_TEXT = 1200, 0x0112002A
# stage: (first sector, file size, original actor list, number of actors, existing line used as the NPCs' speech)
STAGES = {720: (1449, 4632, 0x800A6AB8, 23, 0x30A), 721: (1452, 4356, 0x800A69D4, 11, 0x2DB)}


def raw(lba, off):
    return (lba + off // 2048) * 2352 + 24 + off % 2048


def read(f, lba, off, size):
    out = b""
    while size:
        n = min(size, 2048 - off % 2048)
        f.seek(raw(lba, off))
        out += f.read(n)
        off, size = off + n, size - n
    return out


def write(f, lba, off, data):
    while data:
        n = min(len(data), 2048 - off % 2048)
        f.seek(raw(lba, off))
        f.write(data[:n])
        off, data = off + n, data[n:]


def hi_lo(a):
    lo = a & 0xFFFF
    return (a - (lo - 0x10000 if lo & 0x8000 else lo)) >> 16, lo


def build_script(original):
    """The inn's save scene with the NPC at SAVE_POS. The inn also walks the player to a fixed spot, which in the gym is
    off the floor, so that walk (and the wait for it) is removed: the player stays where the talk started."""
    s = list(struct.unpack("<%dH" % (len(original) // 2), original))
    assert s[:5] == [0x102, 2, 0xCF, 0xD0, 3] and s[5:9] == [0x100, 0x15, 0xAF, 0xC0], "unexpected save script"
    del s[:5]
    s[2:4] = SAVE_POS                               # PLACE(npc, x, y)
    wait = next(i for i in range(len(s) - 1) if s[i:i + 2] == [0x302, 2])
    del s[wait:wait + 2]
    return struct.pack("<%dH" % len(s), *s)


def build_blob(start, actors, entry, script, slots, table):
    """Data appended at address `start`; returns (blob, new list address, cave address)."""
    blob = bytearray()

    def put(data):
        at = start + len(blob)
        blob.extend(data)
        blob.extend(bytes(-len(blob) % 4))
        return at

    inn_actions = put(struct.pack("<4H", 0x7A1E, 1, 0xFFFF, 0))
    save_actions = put(struct.pack("<4H", 0x9001, 0, 0xFFFF, 0))
    inn_talk = put(struct.pack("<3I", 0, inn_actions, entry) + bytes(12))
    save_talk = put(struct.pack("<3I", 0, save_actions, entry) + bytes(12))
    # FieldActorEntry: conditions, talks, id (character), image slot, x, y, direction
    inn = put(struct.pack("<2I6h", 0, inn_talk, 0x14, slots[0], *INN_POS, 7, 0))
    save = put(struct.pack("<2I6h", 0, save_talk, 0x15, slots[1], *SAVE_POS, 7, 0))
    table_at = put(table) if table else None
    script_at = put(script)
    events = put(struct.pack("<5I", SAVE_EVENT, script_at, SAVE_EVENT_TEXT, 0, 0) + struct.pack("<5i", -1, 0, 0, 0, 0))
    actor_list = put(struct.pack("<%dI" % (len(actors) + 3), *actors, inn, save, 0))
    ev_hi, ev_lo = hi_lo(events)
    st_hi, st_lo = hi_lo(EVENTS_FIELD)
    cave = put(struct.pack("<6I",
                           0x3C020000 | ev_hi,              # lui   v0, events
                           0x24420000 | ev_lo,              # addiu v0, v0, events
                           0x3C010000 | st_hi,              # lui   at, FieldState.events
                           0x03E00008,                      # jr    ra
                           0xAC220000 | st_lo,              # sw    v0, ...(at)   (delay slot)
                           0))
    return bytes(blob), actor_list, cave, table_at


def patch_stage(f, number, script):
    lba, size, old_list, count, entry = STAGES[number]
    data = read(f, lba, 0, size)
    word = lambda a: struct.unpack_from("<I", data, a - BASE)[0]
    hi, lo = hi_lo(old_list)
    assert word(LIST_LUI_AT) == 0x3C020000 | hi and word(LIST_ADDIU_AT) == 0x24420000 | lo, f"WSTAG{number}: actor list"
    assert word(JR_RA_AT) == 0x03E00008, f"WSTAG{number}: setup function differs"
    actors = [word(old_list + 4 * i) for i in range(count)]
    assert all(actors) and word(old_list + 4 * count) == 0
    for a in actors:                                # characters and image slots we take must be unused here
        cid, image = struct.unpack_from("<2h", data, a - BASE + 8)
        assert cid not in (0x14, 0x15) and image not in IMAGES[number][1], f"WSTAG{number}: slot already used"
    entries, slots, extra = IMAGES[number]
    table = b""
    if extra:                                       # a longer copy of the table
        table = data[IMAGE_TABLE - BASE:IMAGE_TABLE - BASE + 16 * entries]
        table += b"".join(struct.pack("<8H", *e) for e in extra)
    assert max(slots) < entries + len(extra), f"WSTAG{number}: image slot outside the table"
    blob, new_list, cave, new_table = build_blob(BASE + size, actors, entry, script, slots, table)
    room = -size % 2048
    assert len(blob) <= room, f"WSTAG{number}: {len(blob)} bytes do not fit in {room}"
    assert read(f, lba, size, len(blob)) == bytes(len(blob)), f"WSTAG{number}: padding is not empty"
    write(f, lba, size, blob)
    hi, lo = hi_lo(new_list)
    write(f, lba, LIST_LUI_AT - BASE, struct.pack("<I", 0x3C020000 | hi))
    write(f, lba, LIST_ADDIU_AT - BASE, struct.pack("<I", 0x24420000 | lo))
    write(f, lba, JR_RA_AT - BASE, struct.pack("<I", 0x08000000 | (cave >> 2 & 0x3FFFFFF)))
    if new_table:
        hi, lo = hi_lo(IMAGE_TABLE)
        assert word(TABLE_LUI_AT) == 0x3C020000 | hi and word(TABLE_ADDIU_AT) == 0x24420000 | lo
        hi, lo = hi_lo(new_table)
        write(f, lba, TABLE_LUI_AT - BASE, struct.pack("<I", 0x3C020000 | hi))
        write(f, lba, TABLE_ADDIU_AT - BASE, struct.pack("<I", 0x24420000 | lo))
    print(f"OK: WSTAG{number}: {count} actors + inn and save, {len(blob)} of {room} free bytes used")


def main():
    src, dst = sys.argv[1], sys.argv[2]
    assert os.path.abspath(src) != os.path.abspath(dst), "output must differ from the input"
    with open(src, "rb") as f:
        script = build_script(read(f, INN_LBA, INN_SCRIPT - BASE, INN_SCRIPT_END - INN_SCRIPT))
    with open(src, "rb") as f, open(dst, "wb") as g:
        while chunk := f.read(1 << 24):
            g.write(chunk)
    try:
        with open(dst, "r+b") as g:
            for number in STAGES:
                patch_stage(g, number, script)
    except AssertionError:
        os.remove(dst)                              # never leave a half-patched image behind
        raise


if __name__ == "__main__":
    main()
