"""Fast travel on the in-game world map (Digimon World 3, USA, SLUS-01436).

usage: python patch_fast_travel.py "input.bin" "output.bin"

In the map page of the Status menu: put the cursor on an unlocked location icon and press X.
(Map object fields used: +388 = 1 while hovering an icon, +392 = icon id, +172+4*(id-1) = unlocked flags.)
The destination is stored in the game's "current area" struct (0x8004851C: stage, X, Z); when the menu is
closed completely the game reloads the area from it. Icons shown on the map are the ones the game itself
marks as unlocked, so only places already visited are available.

On an extended overlay (patch_extend_status.py) Square also switches the map between the two servers: the icon
flags are refilled by the game's own function for the other server (visited flags are per area, so only places you
visited there appear), and X then warps to that server's version of the place. The view resets when the menu is
closed.

The input image is only read. All original bytes are checked before anything is written.

Destination data (46 map locations: area ids and coordinates) follows the table used by the European
"Digimon World 2003 Fast Travel" mod by Flawe; the code here is new and written for the USA overlay.

How it fits: the last sector of STSTATUS.PRO has 572 zero bytes after the end of the file (0x8009AA0C..).
The game loads whole sectors, so code and a packed table are placed there, and the X-button handler
(0x80097F0C) is changed to call it.
"""
import os, struct, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mips import assemble, disasm, dis
import overlay_loc as L

BASE = 0x80082448                      # overlays are loaded here
LBA, SIZE, SECTORS = 897, 99780, 49    # STSTATUS.PRO
END, PAD_END = BASE + SIZE, BASE + SECTORS * 2048
HOOK = 0x80097F0C                      # X-button handler: "addiu v0,zero,3 ; sw v0,12(s2)"
HOOK_ORIG = (0x24020003, 0xAE42000C)
STRUCT = 0x8004851C                    # current area: halfword stage, +4 X, +8 Z

# (location id, stage, alt stage, X, Z)  -- id is the map icon index 1..46
TABLE = [
    (1, 0x267, 0x2cf, 0x0000971e, 0x0002bb27),
    (2, 0x266, 0x2ce, 0x000211d3, 0x0001bfec),
    (3, 0x265, 0x2cd, 0x0002af13, 0x00012aab),
    (4, 0x262, 0x2ca, 0x0003603f, 0x00022f2a),
    (5, 0x264, 0x2cc, 0x00022338, 0x0001c06a),
    (6, 0x26f, 0x2d6, 0x0002e97a, 0x00029a2f),
    (7, 0x228, 0x297, 0x00013770, 0x000325ce),
    (8, 0x24d, 0x2b7, 0x00030f0a, 0x0002b2d3),
    (9, 0x268, 0x2d0, 0x00007f08, 0x000155e8),
    (10, 0x261, 0x2c9, 0x0003338a, 0x00019732),
    (11, 0x263, 0x2cb, 0x00010334, 0x000124ce),
    (12, 0x223, 0x292, 0x000194f8, 0x00014c88),
    (13, 0x238, 0x2a5, 0x0001e586, 0x000165fe),
    (14, 0x225, 0x294, 0x0003bed6, 0x0001e4a2),
    (15, 0x22e, 0x29c, 0x00021fda, 0x0001d3d8),
    (16, 0x22b, 0x29a, 0x00020056, 0x00032ea0),
    (17, 0x24c, 0x2b6, 0x0001d328, 0x000344af),
    (18, 0x220, 0x28f, 0x0002717f, 0x0002ad80),
    (19, 0x23d, 0x2aa, 0x000107b8, 0x0001da84),
    (20, 0x200, 0x270, 0x0002d9c8, 0x00019064),
    (21, 0x222, 0x291, 0x0001559e, 0x0001027a),
    (22, 0x21e, 0x28d, 0x0001b34a, 0x000164bb),
    (23, 0x227, 0x296, 0x00016eae, 0x000271e5),
    (24, 0x229, 0x298, 0x00031623, 0x00022327),
    (25, 0x22a, 0x299, 0x0001e845, 0x00029713),
    (26, 0x249, 0x2b3, 0x000148f3, 0x00014b94),
    (27, 0x24b, 0x2b5, 0x0002b51e, 0x00020db4),
    (28, 0x247, 0x2b1, 0x0002855e, 0x0002ae82),
    (29, 0x24a, 0x2b4, 0x0003a220, 0x00024003),
    (30, 0x21d, 0x28c, 0x000371a4, 0x00028252),
    (31, 0x22c, 0x29b, 0x0001d9be, 0x000106dd),
    (32, 0x232, 0x2a0, 0x00015ade, 0x000111cd),
    (33, 0x21f, 0x28e, 0x00025351, 0x00017777),
    (34, 0x25d, 0x2c6, 0x0002183c, 0x0002da64),
    (35, 0x248, 0x2b2, 0x0002512a, 0x00020796),
    (36, 0x242, 0x2af, 0x000233bc, 0x0001a94c),
    (37, 0x239, 0x2a6, 0x0000a9fa, 0x000111bf),
    (38, 0x235, 0x2a3, 0x0003959e, 0x0001071f),
    (39, 0x25b, 0x2c4, 0x00011268, 0x0000b834),
    (40, 0x258, 0x2c1, 0x00020d08, 0x0001abe3),
    (41, 0x23c, 0x2a9, 0x0002586b, 0x0001f6ea),
    (42, 0x23e, 0x2ab, 0x00024f57, 0x0002cff4),
    (43, 0x234, 0x2a2, 0x0003dc56, 0x0001f77c),
    (44, 0x237, 0x2a4, 0x0002d205, 0x000106a6),
    (45, 0x23a, 0x2a7, 0x0002907a, 0x000381ac),
    (46, 0x23b, 0x2a8, 0x000437f2, 0x00029469),
]
assert len(TABLE) == 46 and [t[0] for t in TABLE] == list(range(1, 47))


def pack(table):
    out = b""
    for _, st, alt, x, z in table:
        assert 0x200 <= st < 0x300 and 0x200 <= alt < 0x300 and x < 0x100000 and z < 0x100000
        out += struct.pack("<II", x | (st - 0x200) << 20, z | (alt - 0x200) << 20)
    return out


def hi_lo(addr):
    lo = addr & 0xFFFF
    hi = (addr >> 16) + (1 if lo & 0x8000 else 0)
    return hi & 0xFFFF, lo - 0x10000 if lo & 0x8000 else lo


# --- server toggle (Square on the map); only on an extended overlay, whose extra sectors start at 0x8009AC48 ---
SQ_ADDR, SRV_ADDR, TOGGLE = 0x8009B000, 0x8009B100, 0x8009B3FC
SQ_HOOK = 0x80097EB8                   # map input: "lui s0,0x8005 ; addiu s0,s0,-20616" (just before the X test)
SQ_HOOK_ORIG = (0x3C108005, 0x2610AF78)
FILL_CALL = 0x800999EC                 # "jal is_second_server" inside the function that fills the icon flags
FILL_CALL_ORIG = 0x0C000000 | (0x80099984 >> 2 & 0x3FFFFFF)
IS_SECOND, FILL = 0x80099984, 0x800999CC
# region dependent (USA values; europe.py overrides them)
PAD_TABLE, SOUND_PTR, FLAG_TABLE, ICON_TABLE = 0x8004AF78, 0x800553F0, 0x80048280, 0x8009A910
OBJ_FLAGS, OBJ_HOVER, OBJ_ICON = 172, 388, 392      # map object fields
FORCE_TOGGLE = False                                # install the server toggle even without extra sectors


def build_toggle():
    """Returns (writes, originals): the Square handler, the server-check wrapper and the two hooks."""
    th, tl = hi_lo(TOGGLE)
    ph, pl = hi_lo(PAD_TABLE)
    sh, sl = hi_lo(SOUND_PTR)
    square, _ = assemble(f"""
    square:
        addiu sp,sp,-24
        sw    ra,20(sp)
        lui   s0,{ph}
        addiu s0,s0,{pl}        # pad table (also what the replaced instructions did)
        lw    v0,1012(s0)         # buttons pressed this frame
        nop
        jalr  v0
        move  a0,zero
        sw    v0,16(sp)
        move  a0,zero
        li    a1,15               # Square
        lw    v1,1032(s0)
        nop
        jalr  v1
        nop
        lw    t0,16(sp)
        nop
        srav  t0,t0,v0
        andi  t0,t0,1
        beqz  t0,out
        nop
        lui   t1,{th}
        lbu   t2,{tl}(t1)
        nop
        xori  t2,t2,1
        sb    t2,{tl}(t1)         # view the other server
        addiu t4,s2,{OBJ_FLAGS}
        li    t3,46
    clr:
        sw    zero,0(t4)          # forget the 46 unlocked flags
        addiu t3,t3,-1
        bnez  t3,clr
        addiu t4,t4,4
        sw    zero,{OBJ_HOVER}(s2)        # nothing under the cursor
        jal   {FILL:#x}           # the game's own function refills them for the viewed server
        addiu a0,s2,{OBJ_FLAGS}
        lui   a0,0x8004
        ori   a0,a0,0x513e        # cursor sound
        lui   v0,{sh}
        lw    v0,{sl}(v0)
        nop
        jalr  v0
        nop
    out:
        lw    ra,20(sp)
        nop
        jr    ra
        addiu sp,sp,24
    """, SQ_ADDR)
    server, _ = assemble(f"""
    server:                       # is_second_server() XOR view toggle
        addiu sp,sp,-24
        sw    ra,20(sp)
        jal   {IS_SECOND:#x}
        nop
        lui   v1,{th}
        lbu   v1,{tl}(v1)
        lw    ra,20(sp)
        xor   v0,v0,v1
        jr    ra
        addiu sp,sp,24
    """, SRV_ADDR)
    assert SQ_ADDR + len(square) <= SRV_ADDR and SRV_ADDR + len(server) <= TOGGLE
    sq_hook, _ = assemble(f"jal {SQ_ADDR:#x}\nlui s0,0x8005", SQ_HOOK)
    fill_call, _ = assemble(f"jal {SRV_ADDR:#x}", FILL_CALL)
    writes = [(SQ_HOOK, sq_hook), (FILL_CALL, fill_call), (SQ_ADDR, square), (SRV_ADDR, server)]
    originals = [(SQ_HOOK, struct.pack("<2I", *SQ_HOOK_ORIG)), (FILL_CALL, struct.pack("<I", FILL_CALL_ORIG)),
                 (SQ_ADDR, b"\0" * (TOGGLE + 4 - SQ_ADDR))]
    return writes, originals


def build(extended=False):
    """Returns (code_bytes, table_bytes, code_address, table_address, hook_words)."""
    th_, tl_ = hi_lo(TOGGLE)
    toggle = f"""lui   t8,{th_}
            lbu   t8,{tl_}(t8)
            nop
            xor   t7,t7,t8            # Square toggle: view the other server""" if extended else ""
    tab = pack(TABLE)
    code_addr = END
    for _ in range(2):                           # code length does not depend on the table address
        tab_addr = code_addr + len(code_bytes) if _ else code_addr + 0x100
        th, tl = hi_lo(tab_addr)
        sh_, sl = hi_lo(STRUCT)
        code, _labels = assemble(f"""
        ft_select:
            lw    t0,{OBJ_HOVER}(a0)          # 1 while the cursor is over an icon
            nop
            beqz  t0,done
            nop
            lw    t0,{OBJ_ICON}(a0)          # that icon's id (1..46)
            nop
            addiu t1,t0,-1            # index
            sltiu t2,t1,46
            beqz  t2,done
            nop
            sll   t2,t1,2
            addu  t2,t2,a0
            lw    t2,{OBJ_FLAGS}(t2)          # unlocked flag of that icon
            nop
            beqz  t2,done
            nop
            lui   t3,{th}
            addiu t3,t3,{tl}
            sll   t1,t1,3
            addu  t3,t3,t1            # table entry
            lw    t4,0(t3)            # X | stage<<20
            lw    t5,4(t3)            # Z | altstage<<20
            lui   t6,{sh_}
            addiu t6,t6,{sl}          # &current-area struct
            lh    t7,0(t6)            # stage we are in now
            nop
            slti  t7,t7,0x270         # 1 = first server, 0 = second server
            {toggle}
            srl   t8,t4,20
            srl   t9,t5,20
            bnez  t7,first
            nop
            move  t8,t9
        first:
            addiu t8,t8,0x200
            sh    t8,0(t6)
            lui   t1,0xF
            ori   t1,t1,0xFFFF
            and   t4,t4,t1
            and   t5,t5,t1
            sw    t4,4(t6)
            sw    t5,8(t6)
        done:
            li    v0,3                # original action of the button: leave the map page
            sw    v0,12(a0)
            jr    ra
            nop
        """, code_addr)
        code_bytes = code
    assert tab_addr == code_addr + len(code_bytes), (hex(tab_addr), hex(code_addr + len(code_bytes)))
    hook, _ = assemble(f"jal {code_addr:#x}\nmove a0,s2", HOOK)
    return code_bytes, tab, code_addr, tab_addr, struct.unpack("<2I", hook)


def raw_ranges(ram, data):
    """Yields (raw image offset, bytes) pieces; a write never crosses a sector's 2048-byte data area."""
    off = ram - BASE
    while data:
        sec, so = divmod(off, 2048)
        n = min(len(data), 2048 - so)
        yield (LBA + sec) * 2352 + 24 + so, data[:n]
        data, off = data[n:], off + n


def main():
    global LBA, PAD_END
    src, dst = sys.argv[1], sys.argv[2]
    assert os.path.abspath(src) != os.path.abspath(dst), "output must differ from the input"
    LBA, cnt = L.location(src)                       # works on the original layout and on patch_extend_status.py's
    PAD_END = BASE + cnt * 2048
    extended = FORCE_TOGGLE or cnt > SECTORS
    code, tab, code_addr, tab_addr, hook = build(extended)
    total = len(code) + len(tab)
    limit = BASE + SECTORS * 2048                    # fast travel itself stays in the padding of the last sector
    assert code_addr + total <= limit, f"does not fit: {total} bytes, {limit - code_addr} free"
    print(f"code {len(code)} bytes at {code_addr:#x}, table {len(tab)} bytes at {tab_addr:#x}; free after: {limit - code_addr - total}")

    writes = [(HOOK, struct.pack("<2I", *hook)), (code_addr, code), (tab_addr, tab)]
    originals = [(HOOK, struct.pack("<2I", *HOOK_ORIG)), (code_addr, b"\0" * total)]
    if extended:                                     # Square switches servers
        w, o = build_toggle()
        writes += w
        originals += o
        print("server toggle: Square on the map (routines in the extra sectors)")
    with open(src, "rb") as f:
        for ram, expected in originals:
            for off, piece in raw_ranges(ram, expected):
                f.seek(off)
                assert f.read(len(piece)) == piece, f"bytes at {ram:#x} differ from what is expected; nothing written"
    with open(src, "rb") as f, open(dst, "wb") as g:
        while chunk := f.read(1 << 24):
            g.write(chunk)
    with open(dst, "r+b") as g:
        for ram, data in writes:
            for off, piece in raw_ranges(ram, data):
                g.seek(off)
                g.write(piece)
    a, b = open(src, "rb").read(), bytearray(open(dst, "rb").read())
    assert len(a) == len(b)
    for ram, data in writes:                      # undo our writes in the copy -> must equal the input
        for off, piece in raw_ranges(ram, data):
            assert b[off:off + len(piece)] == piece
            b[off:off + len(piece)] = a[off:off + len(piece)]
    assert bytes(b) == a, "unexpected differences"
    print("OK: only the hook, the code and the table differ from the input")
    for ad, w, t in disasm(code, code_addr):
        print(f"  {ad:08x} {w:08x} {t}")


if __name__ == "__main__":
    main()
