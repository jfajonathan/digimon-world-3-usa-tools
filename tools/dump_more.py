import struct, sys, re

BIN = sys.argv[1]
ORIG = bytes.fromhex(
    "2138c0000480023c842b48242120000" "10c008924060082900000000012004010"
    "000000000100c6242118000021 28e000".replace(" ", "")
    + "2110670021104800070042900000000005004010000000007000828e00000000"
    "010042247000 82ae0100632403006228f4ff4014211065000400842 42a108900".replace(" ", "")
    + "e8ff40140400e724")
assert len(ORIG) == 0x78, len(ORIG)

data = open(BIN, "rb").read()
assert len(data) % 2352 == 0
# user data (2048 bytes) of every MODE2 form 1 sector, concatenated
user = b"".join(data[i + 24:i + 24 + 2048] for i in range(0, len(data), 2352))

def raw(u):
    return u // 2048 * 2352 + 24 + u % 2048

words = struct.unpack("<30I", ORIG)
def mask(w):  # ignore immediates of lui/addiu on addresses, keep the opcode+registers
    op = w >> 26
    return 0xFFFF0000 if op in (0x0F, 0x09, 0x23, 0x24, 0x28, 0x2B) else 0xFFFFFFFF
pat = b""
for w in words:
    m = mask(w)
    b = struct.pack("<I", w)
    pat += (b"..\\" if False else b"")
    pat += (b".." + re.escape(b[2:])) if m == 0xFFFF0000 else re.escape(b)

print("exact:", [hex(m.start()) for m in re.finditer(re.escape(ORIG), user)])
hits = [m.start() for m in re.finditer(pat, user, re.S) if m.start() % 4 == 0]
print("fuzzy:", [hex(h) for h in hits])
for h in hits:
    print("== user", hex(h), "raw", hex(raw(h)), "lba", h // 2048, "in-sector", h % 2048)
    for off in range(0x180, 0x2c0, 4):
        w = struct.unpack_from("<I", user, h + off)[0]
        print(f"{off:+05x} {w:08x}")

