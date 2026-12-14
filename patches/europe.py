"""All the mods for Digimon World 2003 (Europe, SLES-03936).

usage: python europe.py "input.bin" "output.bin"

Input is a raw 2352-byte/sector image (decode .ecm with tools/unecm.py first). Applies, in order: XP share with full EXP
and DVEXP, no skill-EXP penalties, fast travel with the two-server toggle (Square) and the equipped-digivolution swap.

Unlike the USA version nothing has to be moved on the disc: the last sector of the European status overlay has 1464
free bytes, enough for both features. Addresses were found by matching the USA code (tools/eumatch.py, euverify.py).
"""
import os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import overlay_loc as L
import patch_fast_travel as FT
import patch_evo_swap as EV
import patch_dvexp_penalty as DV

OV = 0x80082CB0                                         # overlays load here (USA: 0x80082448)
STATUS_SIZE, STATUS_SECTORS = 100936, 50
STATUS_END = OV + STATUS_SIZE                           # 0x8009B6F8
PAD_LIMIT = OV + STATUS_SECTORS * 2048                  # 0x8009BCB0

XP_LBA, XP_SIZE = 795, 26104                            # STFGTREP.PRO
XP_BLOCK, XP_RET, XP_SRA, XP_SUBU, XP_DVCOUNT = 0x800858F4, 0x8008596C, 0x80085A2C, 0x80085A34, 0x80086954
XP_FLAGS_LO = 0x2B8A                                    # party flags at 0x80042B8A (USA 0x80042796)


def apply():
    """Points the patch modules (and their tests) at the European addresses."""
    L.OV_BASE, L.LBA_ENTRY, L.COUNT_ENTRY = OV, 0x80045788, 0x800478B2
    L.ORIG_LBA, L.ORIG_SECTORS, L.ORIG_SIZE = 903, STATUS_SECTORS, STATUS_SIZE

    FT.BASE, FT.SIZE, FT.SECTORS, FT.LBA = OV, STATUS_SIZE, STATUS_SECTORS, 903
    FT.END, FT.PAD_END = STATUS_END, PAD_LIMIT
    FT.HOOK, FT.SQ_HOOK, FT.FILL_CALL = 0x80098B64, 0x80098B10, 0x8009A6D8
    FT.IS_SECOND, FT.FILL = 0x8009A670, 0x8009A6B8
    FT.STRUCT = 0x80048D68
    FT.PAD_TABLE, FT.SOUND_PTR, FT.FLAG_TABLE, FT.ICON_TABLE = 0x8004B7D0, 0x80055C48, 0x80048ABC, 0x8009B5FC
    FT.OBJ_FLAGS, FT.OBJ_HOVER, FT.OBJ_ICON = 168, 384, 388
    FT.SQ_HOOK_ORIG = (0x3C108005, 0x2610B7D0)
    FT.FILL_CALL_ORIG = 0x0C000000 | (FT.IS_SECOND >> 2 & 0x3FFFFFF)
    FT.FORCE_TOGGLE = True
    # placement inside the free bytes: X routine + table, Square handler, server check, swap routine, view byte
    FT.TOGGLE = PAD_LIMIT - 4
    FT.SQ_ADDR, FT.SRV_ADDR = STATUS_END + 0x300, STATUS_END + 0x3C0        # provisional, sizes are checked below
    code, table, *_ = FT.build(True)
    FT.SQ_ADDR = STATUS_END + len(code) + len(table)
    FT.SRV_ADDR = FT.SQ_ADDR + 0x100
    writes, _ = FT.build_toggle()
    square, server = writes[2][1], writes[3][1]
    FT.SRV_ADDR = FT.SQ_ADDR + len(square)
    writes, _ = FT.build_toggle()
    assert len(writes[2][1]) == len(square)

    EV.OV_BASE, EV.LBA, EV.SIZE, EV.SECTORS = OV, 903, STATUS_SIZE, STATUS_SECTORS
    EV.HOOK, EV.REDRAW, EV.DETAIL = 0x80089D98, 0x8008865C, 0x80088A44
    EV.HOOK_ORIG = (0x2451B7D0, 0x8E2203F4)
    EV.PAD_TABLE, EV.SOUND_PTR, EV.GAME = FT.PAD_TABLE, FT.SOUND_PTR, 0x80048D34
    EV.COMMIT_PTR, EV.ROOKIE_PTR_OFF = 0x8004B470, 10008
    EV.OBJ_REG, EV.TMP_REG = "s3", "s2"
    EV.CAVE = FT.SRV_ADDR + len(server)
    EV.CAVE_SIZE = FT.TOGGLE - EV.CAVE

    DV.BASE, DV.LBA, DV.SIZE = OV, XP_LBA, XP_SIZE
    DV.FUNC, DV.DIVISOR_AT, DV.CAP_AT, DV.DV_COUNT = 0x80086924, 0x80086960, 0x80086A20, XP_DVCOUNT
    DV.STATS_PTR, DV.DIGIMON_PTR, DV.ENTRY_PTR = 0x8004B484, 0x8005CCA0, 0x8004B47C
    DV.DIVISOR_ORIG = DV.DIVISOR_ORIG.replace("08021823", "08021a68")   # the two absolute jumps move with the code
    DV.CAP_ORIG = DV.CAP_ORIG.replace("08021855", "08021a9a")


def xp_share(src, dst):
    """The XP share of patch_xp_share.py with European addresses (same routine, load-delay fix included)."""
    orig_block = [0x00C03821, 0x3C028004, 0x24482B84, 0x01002021, 0x2489000C, 0x90820006, 0x00000000, 0x10400012,
                  0x00000000, 0x24C60001, 0x00001821, 0x00E02821, 0x00671021, 0x00481021, 0x90420007, 0x00000000,
                  0x10400005, 0x00000000, 0x8E820070, 0x00000000, 0x24420001, 0xAE820070, 0x24630001, 0x28620003,
                  0x1440FFF4, 0x00651021, 0x24840004, 0x0089102A, 0x1440FFE8, 0x24E70004]
    new_block = [0x3C088004, 0x25080000 | XP_FLAGS_LO, 0x34090FFF, 0x2403000C, 0x00005021,
                 0x91020000, 0x312B0001, 0x11600003, 0x00000000, 0x24020001, 0xA1020000, 0x01425021, 0x00094842,
                 0x25080001, 0x2463FFFF, 0x1460FFF5, 0x00000000,
                 0x3C088004, 0x25080000 | XP_FLAGS_LO, 0x91020000, 0x91030004, 0x91090008, 0x00433021, 0x00C93021,
                 0x01465023, 0x8E820070, 0x00000000, 0x004A1021,
                 0x08000000 | (XP_RET >> 2 & 0x3FFFFFF), 0xAE820070]
    pack = lambda ws: struct.pack("<%dI" % len(ws), *ws)
    plan = [(XP_BLOCK, pack(orig_block), pack(new_block)),
            (XP_SRA, pack([0x000217C3]), pack([0])),                    # x3: no divide by 3
            (XP_SUBU, pack([0x0142A823]), pack([0x0040A821])),
            (XP_DVCOUNT, pack([0x00E08821]), pack([0x00008821]))]       # full DVEXP

    def raw(ram):
        off = ram - OV
        return (XP_LBA + off // 2048) * 2352 + 24 + off % 2048

    with open(src, "rb") as f:
        for ram, old, new in plan:
            assert (ram - OV) % 2048 + len(old) <= 2048 and len(old) == len(new)
            f.seek(raw(ram))
            assert f.read(len(old)) == old, f"XP share: unexpected bytes at {ram:#x}; nothing written"
    with open(src, "rb") as f, open(dst, "wb") as g:
        while chunk := f.read(1 << 24):
            g.write(chunk)
    with open(dst, "r+b") as g:
        for ram, old, new in plan:
            g.seek(raw(ram))
            g.write(new)
    print("OK: XP share, x3 and full DVEXP")


def main():
    src, dst = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    assert src != dst, "output must differ from the input"
    apply()
    steps = [dst + f".step{i}" for i in (1, 2, 3)]
    xp_share(src, steps[0])
    for module, a, b in ((DV, steps[0], steps[1]), (FT, steps[1], steps[2]), (EV, steps[2], dst)):
        sys.argv = [module.__file__, a, b]
        module.main()
    for s in steps:
        os.remove(s)


if __name__ == "__main__":
    main()
