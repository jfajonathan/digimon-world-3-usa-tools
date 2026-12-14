"""Converts a Digimon World 3 (USA) memory card save to the Digimon World 2003 (Europe) layout.

usage: python convert_save.py "usa.mcd" "output.mcd" [--name eur|usa]

The input card is only read; the output is a full copy of it with the DW3 save converted.
--name picks the save file name: "eur" = BESLES-03936DMW3-EUR (default), "usa" = BASLUS-01436DMW3-USA (the European
game uses the American name in one of its language settings).

Format (from the ReGame-Labs/dw3_decomp matching decompilation):
  * card file: 4 blocks; info section at iconCount*0x80+0x80 (0x100 bytes), then 3 save slots of 0x2700 bytes;
  * a slot holds the first GAME_SAVE_SIZE bytes of GameState: 0x26BC (USA), 0x26C4 (Europe);
  * byte 0 = XOR of bytes 4..GAME_SAVE_SIZE-1, byte 2 = save version: 3 (USA), 4 (Europe);
  * everything below 0x2644 is laid out the same; 13 event-flag bit sets follow, at other offsets/sizes in Europe.

Tested: a converted mid-game save loaded in the European game. Not verified: that every event flag means the same
in both versions.
"""
import functools, operator, struct, sys

CARD_SIZE, BLOCK, FRAME = 131072, 8192, 128
US_NAME, EU_NAME = b"BASLUS-01436DMW3-USA", b"BESLES-03936DMW3-EUR"
US_SIZE, EU_SIZE, SLOT = 0x26BC, 0x26C4, 0x2700
US_VERSION, EU_VERSION = 3, 4
COMMON = 0x2644

#        group, USA offset, USA size, EU offset, EU size
FLAGS = [(0x02, 0x2644, 0x0D, 0x2644, 0x12),
         (0x04, 0x2651, 0x02, 0x2656, 0x02),
         (0x06, 0x2653, 0x01, 0x2658, 0x01),
         (0x08, 0x2654, 0x01, 0x2659, 0x01),
         (0x0A, 0x2655, 0x02, 0x265A, 0x04),
         (0x0C, 0x2657, 0x08, 0x265E, 0x08),
         (0x0E, 0x265F, 0x0C, 0x2666, 0x0C),
         (0x10, 0x266B, 0x02, 0x2672, 0x04),
         (0x18, 0x266D, 0x01, 0x2676, 0x02),
         (0x1A, 0x266E, 0x09, 0x2678, 0x09),
         (0x1C, 0x2677, 0x0B, 0x2681, 0x0B),
         (0x20, 0x2682, 0x1E, 0x268C, 0x1E),
         (0x40, 0x26A0, 0x1C, 0x26AA, 0x1A)]


def xor(data):
    return functools.reduce(operator.xor, data, 0)


def convert_slot(slot):
    """Converts one 0x2700-byte USA slot; returns (new_slot, warnings). Raises ValueError if it is not a valid save."""
    if slot[2] != US_VERSION:
        raise ValueError(f"save version is {slot[2]}, expected {US_VERSION} (USA)")
    if xor(slot[4:US_SIZE]) & ~slot[0] & 0xFF:          # the game's own test
        raise ValueError("checksum does not match: the save is damaged or not from the USA version")
    out = bytearray(SLOT)
    out[:COMMON] = slot[:COMMON]
    warnings = []
    for group, uo, usz, eo, esz in FLAGS:
        n = min(usz, esz)
        out[eo:eo + n] = slot[uo:uo + n]
        lost = slot[uo + n:uo + usz]
        if any(lost):
            warnings.append(f"flag set {group:#04x}: {len(lost)} byte(s) with bits set do not fit in Europe: {lost.hex()}")
    out[2] = EU_VERSION
    out[0] = xor(out[4:EU_SIZE])
    return bytes(out), warnings


def find_save(card):
    """(directory frame number, [blocks]) of the USA save file."""
    for n in range(1, 16):
        d = card[n * FRAME:(n + 1) * FRAME]
        if d[0] == 0x51 and d[10:31].split(b"\0")[0] == US_NAME:
            blocks, i = [n], n
            while (nxt := struct.unpack_from("<H", card, i * FRAME + 8)[0]) != 0xFFFF:
                i = nxt + 1
                blocks.append(i)
            return n, blocks
    raise ValueError("no Digimon World 3 (USA) save on this card")


def convert_card(card, name=EU_NAME):
    """Returns (new card bytes, report lines)."""
    if len(card) != CARD_SIZE:
        raise ValueError("not a raw 128 KB memory card image")
    frame, blocks = find_save(card)
    if len(blocks) != 4:
        raise ValueError(f"expected a 4-block save, found {len(blocks)}")
    data = bytearray(b"".join(card[b * BLOCK:(b + 1) * BLOCK] for b in blocks))
    info = (data[2] & 0x0F) * FRAME + FRAME
    if data[info + 4:info + 8] != b"DMW3":
        raise ValueError("save header not recognised")
    report, converted = [], 0
    for k in range(3):
        at = info + 0x100 + k * SLOT
        slot = bytes(data[at:at + SLOT])
        if slot[2] == 0xFF or not any(slot[:64]):
            report.append(f"slot {k + 1}: empty, left as is")
            continue
        new, warnings = convert_slot(slot)
        data[at:at + SLOT] = new
        converted += 1
        report.append(f"slot {k + 1}: converted")
        report += [f"  warning: {w}" for w in warnings]
    if not converted:
        raise ValueError("no saved game in any slot")
    data[info + 2] = EU_VERSION                       # not covered by the info checksum (which starts at "DMW3")
    out = bytearray(card)
    for i, b in enumerate(blocks):
        out[b * BLOCK:(b + 1) * BLOCK] = data[i * BLOCK:(i + 1) * BLOCK]
    d = frame * FRAME
    out[d + 10:d + 10 + len(name) + 1] = name + b"\0"
    out[d + 127] = xor(out[d:d + 127])
    report.append(f"file name: {name.decode()}")
    return bytes(out), report


def main():
    args = sys.argv[1:]
    name = EU_NAME
    if "--name" in args:
        i = args.index("--name")
        name = {"eur": EU_NAME, "usa": US_NAME}[args[i + 1]]
        del args[i:i + 2]
    src, dst = args
    with open(src, "rb") as f:
        card = f.read()
    new, report = convert_card(card, name)
    with open(dst, "xb") as f:                        # never overwrite
        f.write(new)
    print("\n".join(report))
    print("written:", dst)


if __name__ == "__main__":
    main()
