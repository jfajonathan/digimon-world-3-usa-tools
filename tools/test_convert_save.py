"""Tests convert_save.py on a synthetic memory card (no game data needed)."""
import os, random, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convert_save as C

# the flag sets must tile both layouts exactly
for side, size in ((0, C.US_SIZE), (1, C.EU_SIZE)):
    pos = C.COMMON
    for group, uo, usz, eo, esz in C.FLAGS:
        off, n = ((uo, usz), (eo, esz))[side]
        assert off == pos, (hex(group), side)
        pos += n
    assert pos == size


def make_slot(rng):
    s = bytearray(rng.randbytes(C.SLOT))
    s[2] = C.US_VERSION
    s[0x26A0 + 0x1A:0x26BC] = b"\0\0"                 # the two bytes Europe has no room for
    s[0] = C.xor(s[4:C.US_SIZE])
    return bytes(s)


def make_card(slots):
    card = bytearray(C.CARD_SIZE)
    for i in range(4):                                # directory: 4 linked blocks
        d = (i + 1) * C.FRAME
        card[d] = 0x51 if i == 0 else 0x52
        struct.pack_into("<IH", card, d + 4, 4 * C.BLOCK if i == 0 else 0, i + 1 if i < 3 else 0xFFFF)
        if i == 0:
            card[d + 10:d + 10 + len(C.US_NAME)] = C.US_NAME
        card[d + 127] = C.xor(card[d:d + 127])
    data = bytearray(4 * C.BLOCK)
    data[:3] = b"SC\x13"
    info = 3 * C.FRAME + C.FRAME
    data[info + 2] = C.US_VERSION
    data[info + 4:info + 8] = b"DMW3"
    for k in range(3):
        at = info + 0x100 + k * C.SLOT
        data[at:at + C.SLOT] = slots[k] if slots[k] else b"\xff" * C.SLOT
    card[C.BLOCK:5 * C.BLOCK] = data
    card[5 * C.BLOCK:6 * C.BLOCK] = rng.randbytes(C.BLOCK)        # another game's block
    return bytes(card), info


rng = random.Random(3)
slots = [make_slot(rng), None, make_slot(rng)]
card, info = make_card(slots)
new, report = C.convert_card(card)
data = new[C.BLOCK:5 * C.BLOCK]
for k, old in enumerate(slots):
    at = info + 0x100 + k * C.SLOT
    s = data[at:at + C.SLOT]
    if old is None:
        assert s == b"\xff" * C.SLOT
        continue
    assert s[2] == C.EU_VERSION and C.xor(s[4:C.EU_SIZE]) == s[0], "Europe's checks must pass"
    assert s[4:C.COMMON] == old[4:C.COMMON], "common part must be identical"
    for group, uo, usz, eo, esz in C.FLAGS:          # same bit number in the same set
        for bit in range(min(usz, esz) * 8):
            assert (s[eo + bit // 8] >> bit % 8 & 1) == (old[uo + bit // 8] >> bit % 8 & 1), (hex(group), bit)
        assert not any(s[eo + min(usz, esz):eo + esz]), "new flags must start clear"
    assert not any(s[C.EU_SIZE:])
assert data[info + 2] == C.EU_VERSION and data[info + 4:info + 0x100] == card[C.BLOCK + info + 4:C.BLOCK + info + 0x100]
d = new[C.FRAME:2 * C.FRAME]
assert d[10:30] == C.EU_NAME and C.xor(d[:127]) == d[127]
assert new[5 * C.BLOCK:] == card[5 * C.BLOCK:] and new[2 * C.FRAME:C.BLOCK] == card[2 * C.FRAME:C.BLOCK], "rest untouched"
assert C.convert_card(card, C.US_NAME)[0][C.FRAME + 10:C.FRAME + 30] == C.US_NAME

# refusals
bad = bytearray(slots[0]); bad[100] ^= 0x55
for broken, why in ((bytes(bad), "checksum"), (bytes([slots[0][0], slots[0][1], 9]) + slots[0][3:], "version")):
    try:
        C.convert_card(make_card([broken, None, None])[0])
        raise AssertionError("accepted a bad save")
    except ValueError as e:
        assert why in str(e), e
# bits that do not fit are reported
s = bytearray(slots[0]); s[0x26BB] = 0x80; s[0] = C.xor(s[4:C.US_SIZE])
assert any("warning" in line for line in C.convert_card(make_card([bytes(s), None, None])[0])[1])
print("OK: layout, checksums, version, flag bits, file name, untouched data, refusals and warnings")
