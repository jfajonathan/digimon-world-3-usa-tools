"""EXP Share + EXP multiplier for Digimon World 3 (USA, SLUS-01436).

usage: python patch_xp_share.py "original.bin" "output.bin" [1|3]

The original image is only read; the output file is (re)created from it.
EXP Share: port of the PAL routine in github.com/RichardPacco/DMW2003-Exp-Share (all 12 party
flags forced), with USA addresses and the load-delay hazard on `lw v0,0x70(s4)` fixed.
x3: with all three members sharing, the game gives each one EXP/3. Two instructions in that
branch are changed so each one gets the full EXP (3 times the share). 1 keeps the split.
DVEXP: the game divides digivolution EXP by the number of flagged slots (9 with EXP Share).
One instruction makes it see a count of zero, so each digivolution gets the undivided DVEXP.
"""
import os, shutil, struct, sys

src, dst = sys.argv[1], sys.argv[2]
mult = int(sys.argv[3]) if len(sys.argv) > 3 else 3
assert mult in (1, 3), "multiplier must be 1 or 3"
assert os.path.abspath(src) != os.path.abspath(dst), "output must differ from the original"


def raw(user_offset):             # MODE2/2352: 24-byte header, 2048 bytes of data per sector
    return user_offset // 2048 * 2352 + 24 + user_offset % 2048


BLOCK_USER, BLOCK_RAM = 0x18D3C8, 0x80085010
FLAGS_LO = 0x2796                 # party flags at 0x80042796..0x800427A1 (PAL: 0x80042B8A)
RET = 0x80085088                  # end of the replaced block (PAL: 0x8008596C)
SRA_RAM, SUBU_RAM = 0x80085148, 0x80085150   # three-member branch: s5 = EXP / 3

SHARE_ORIG = [
    0x00C03821, 0x3C028004, 0x24482790, 0x01002021, 0x2489000C, 0x90820006, 0x00000000, 0x10400012,
    0x00000000, 0x24C60001, 0x00001821, 0x00E02821, 0x00671021, 0x00481021, 0x90420007, 0x00000000,
    0x10400005, 0x00000000, 0x8E820070, 0x00000000, 0x24420001, 0xAE820070, 0x24630001, 0x28620003,
    0x1440FFF4, 0x00651021, 0x24840004, 0x0089102A, 0x1440FFE8, 0x24E70004,
]
SHARE_NEW = [
    0x3C088004,                    # lui   t0,0x8004
    0x25080000 | FLAGS_LO,         # addiu t0,t0,flags
    0x34090FFF,                    # ori   t1,zero,0xFFF   (all members, all slots)
    0x2403000C,                    # li    v1,12
    0x00005021,                    # move  t2,zero
    0x91020000,                    # loop: lbu v0,0(t0)
    0x312B0001,                    # andi  t3,t1,1
    0x11600003,                    # beqz  t3,+3
    0x00000000,
    0x24020001,                    # li    v0,1
    0xA1020000,                    # sb    v0,0(t0)
    0x01425021,                    # addu  t2,t2,v0
    0x00094842,                    # srl   t1,t1,1
    0x25080001,                    # addiu t0,t0,1
    0x2463FFFF,                    # addiu v1,v1,-1
    0x1460FFF5,                    # bnez  v1,loop
    0x00000000,
    0x3C088004,
    0x25080000 | FLAGS_LO,
    0x91020000,                    # lbu v0,0(t0)
    0x91030004,                    # lbu v1,4(t0)
    0x91090008,                    # lbu t1,8(t0)
    0x00433021,                    # addu  a2,v0,v1
    0x00C93021,                    # addu  a2,a2,t1       (a2 = rookies)
    0x01465023,                    # subu  t2,t2,a2       (t2 = digivolution slots)
    0x8E820070,                    # lw    v0,0x70(s4)
    0x00000000,                    # nop   (load delay)
    0x004A1021,                    # addu  v0,v0,t2
    0x08000000 | ((RET >> 2) & 0x03FFFFFF),  # j RET
    0xAE820070,                    # sw    v0,0x70(s4)    (branch delay slot)
]

# (name, raw offset, original bytes, new bytes)
PATCHES = [("EXP Share", raw(BLOCK_USER), struct.pack("<30I", *SHARE_ORIG), struct.pack("<30I", *SHARE_NEW))]
if mult == 3:
    for ram, old, new in ((SRA_RAM, 0x000217C3, 0x00000000),    # sra v0,v0,31  -> nop (keep EXP in v0)
                          (SUBU_RAM, 0x0142A823, 0x0040A821)):  # subu s5,t2,v0 -> move s5,v0
        PATCHES.append(("EXP x3", raw(BLOCK_USER + ram - BLOCK_RAM),
                        struct.pack("<I", old), struct.pack("<I", new)))
DV_COUNT_RAM = 0x80086040         # DVEXP function: addu s1,a3,zero (s1 = flagged slots)
PATCHES.append(("full DVEXP", raw(BLOCK_USER + DV_COUNT_RAM - BLOCK_RAM),
                struct.pack("<I", 0x00E08821), struct.pack("<I", 0x00008821)))  # -> move s1,zero

with open(src, "rb") as f:
    for name, off, old, new in PATCHES:
        f.seek(off)
        assert f.read(len(old)) == old, f"{name}: unexpected original bytes; nothing written"
        assert (off % 2352) - 24 + len(old) <= 2048
shutil.copyfile(src, dst)
with open(dst, "r+b") as f:
    for name, off, old, new in PATCHES:
        f.seek(off)
        f.write(new)

a, b = open(src, "rb").read(), bytearray(open(dst, "rb").read())
for name, off, old, new in PATCHES:
    assert b[off:off + len(new)] == new, name
    b[off:off + len(old)] = old
    print("applied", name, "at", hex(off))
assert bytes(b) == a, "unexpected differences"
print("OK: no other bytes differ from the original")
