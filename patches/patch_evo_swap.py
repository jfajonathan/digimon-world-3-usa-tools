"""Change the equipped digivolutions from the Status menu, without visiting Pixiemon (Digimon World 3, USA).

usage: python patch_evo_swap.py "input.bin" "output.bin"

On the "Choose digivolve" page of the Status menu, move the focus to the list of equipped digivolutions
(press Right), pick a slot with Up/Down and press R1 / L1: the slot gets the next / previous digivolution the
Digimon already learned that is not equipped in another slot. The change is saved the same way the Digimon Lab
(Pixiemon) saves it, and the list and details are redrawn.

How: the state-4 handler of the page (0x8008941C, list focused) is hooked to call a routine placed in the 572 zero
bytes after the end of STSTATUS.PRO (0x8009AA0C..0x8009AC48; the game loads whole sectors, so they are in RAM).
The routine reuses the game's own functions: pad reading (0x8004AF78 table), rookie lookup (0x8004ABF4), the Lab's
commit (0x8004AC18 -> 0x8001746C) and the page's own redraw functions (0x80087D5C names, 0x80088114 details).

That padding is shared with patch_fast_travel.py: on the original layout only one of the two can use it, and this
script refuses to write if the space is not empty. If the overlay was first extended with patch_extend_status.py, the
routine goes into the extra sectors (0x8009AC48..) instead and both features coexist.

Data model (from the Lab code): rookie block = 0x80048C48 + 988*k; learned digivolutions = 44 records of 20 bytes
at block+0x58 (halfword +0 is the value stored in the equipped list); equipped list = 3 halfwords at block+0x50.
The page keeps a working copy of the equipped values at object+116 and their count at object+124.

Lesson learned: a first version put the routine in an executable function that looked unreferenced. It was not: the
compiler had hoisted two instructions before its "addiu sp" prologue, so its real entry (0x8002468C) was referenced
from a table, and the game froze at boot. Do not infer dead code from prologues alone.
"""
import os, re, struct, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mips import assemble, disasm
import overlay_loc as L

OV_BASE, LBA, SIZE, SECTORS = 0x80082448, 897, 99780, 49
CAVE = OV_BASE + SIZE                  # 0x8009AA0C: padding of the last sector (shared with fast travel)
CAVE_SIZE = OV_BASE + SECTORS * 2048 - CAVE      # 572
EXT_CAVE = OV_BASE + SECTORS * 2048    # 0x8009AC48: first byte of the extra sectors made by patch_extend_status.py
HOOK = 0x8008941C                      # STSTATUS: state 4, list focused: "addiu s1,v0,-20616 ; lw v0,1012(s1)"
HOOK_ORIG = (0x2451AF78, 0x8E2203F4)
REDRAW, DETAIL = 0x80087D5C, 0x80088114
# region dependent (USA values; europe.py overrides them)
PAD_TABLE, SOUND_PTR, GAME, COMMIT_PTR, ROOKIE_PTR_OFF = 0x8004AF78, 0x800553F0, 0x800484E8, 0x8004AC18, 9996
OBJ_REG, TMP_REG = 's2', 's3'          # register holding the page object / a free saved register

ASM = """
evo_cycle:
    addiu sp,sp,-48
    sw    ra,44(sp)
    sw    s0,40(sp)
    sw    s3,36(sp)
    sw    s5,32(sp)
    sw    s6,28(sp)
    sw    s7,24(sp)
    lw    v0,1012(s1)            # pad: buttons pressed this frame
    nop
    jalr  v0
    move  a0,zero
    move  s6,v0
    move  a0,zero                # R1 (button 11): next
    li    a1,11
    lw    v1,1032(s1)
    nop
    jalr  v1
    nop
    srav  s0,s6,v0
    andi  s0,s0,1
    bnez  s0,go
    li    s5,1
    move  a0,zero                # L1 (button 10): previous
    li    a1,10
    lw    v1,1032(s1)
    nop
    jalr  v1
    nop
    srav  s0,s6,v0
    andi  s0,s0,1
    beqz  s0,leave
    li    s5,-1
go:
    lui   s7,0x8005
    addiu s7,s7,-31512           # 0x800484E8
    lw    a0,112(s2)
    lw    v0,9996(s7)            # rookie index of this page
    nop
    jalr  v0
    nop
    move  s3,v0
    sll   v1,s3,5
    subu  v1,v1,s3
    sll   v1,v1,3
    subu  v1,v1,s3
    sll   v1,v1,2                # rookie * 988
    addu  s6,v1,s7
    addiu s6,s6,0x7B8            # first learned record (20 bytes each, 44 of them)
    lw    t0,92(s2)              # selected slot
    lw    t1,124(s2)             # number of equipped digivolutions
    nop
    sltu  t2,t0,t1
    beqz  t2,leave
    sll   t0,t0,1
    addu  s0,s2,t0
    lh    t9,116(s0)             # current value of the slot
    nop
    li    t3,0
find:
    sll   t4,t3,2
    addu  t4,t4,t3
    sll   t4,t4,2
    addu  t4,t4,s6
    lh    t5,0(t4)
    nop
    beq   t5,t9,found
    nop
    addiu t3,t3,1
    slti  t6,t3,44
    bnez  t6,find
    nop
    b     leave
    nop
found:
    li    s7,44                  # at most one lap
step:
    addu  t3,t3,s5
    bgez  t3,nowrap0
    nop
    li    t3,43
nowrap0:
    slti  t6,t3,44
    bnez  t6,nowrap1
    nop
    li    t3,0
nowrap1:
    sll   t4,t3,2
    addu  t4,t4,t3
    sll   t4,t4,2
    addu  t4,t4,s6
    lh    t5,0(t4)               # candidate
    nop
    slti  t6,t5,4                # empty / not a learned digivolution
    bnez  t6,again
    nop
    lh    t6,116(s2)
    lh    t7,118(s2)
    lh    t8,120(s2)
    nop
    beq   t5,t6,again            # already equipped
    nop
    beq   t5,t7,again
    nop
    beq   t5,t8,again
    nop
    b     apply
    nop
again:
    addiu s7,s7,-1
    bgtz  s7,step
    nop
    b     leave
    nop
apply:
    sh    t5,116(s0)             # working copy
    move  a0,s3
    lui   t0,0x8005
    lw    t0,-21480(t0)          # 0x8004AC18: the Lab's "save equipped digivolutions"
    nop
    jalr  t0
    addiu a1,s2,116
    move  a0,s2                  # redraw the three names and the details panel
    move  a1,s4
    li    a2,1
    jal   {REDRAW}
    nop
    move  a0,s2
    move  a1,s4
    li    a2,1
    jal   {DETAIL}
    nop
    lui   a0,0x8004
    ori   a0,a0,0x513e           # cursor sound
    lui   v0,0x8005
    lw    v0,21488(v0)
    nop
    jalr  v0
    nop
leave:
    lw    ra,44(sp)
    lw    s0,40(sp)
    lw    s3,36(sp)
    lw    s5,32(sp)
    lw    s6,28(sp)
    lw    s7,24(sp)
    lw    v0,1012(s1)            # what the replaced instruction loaded
    jr    ra
    addiu sp,sp,48
"""


def signed_low(addr):
    low = addr & 0xFFFF
    return low - 0x10000 if low & 0x8000 else low


def source():
    """The routine with this region's addresses and register choice."""
    asm = ASM.replace("{REDRAW}", hex(REDRAW)).replace("{DETAIL}", hex(DETAIL))
    for old, new in (("-31512", str(signed_low(GAME))), ("9996(s7)", f"{ROOKIE_PTR_OFF}(s7)"),
                     ("-21480(t0)", f"{signed_low(COMMIT_PTR)}(t0)"), ("21488(v0)", f"{signed_low(SOUND_PTR)}(v0)")):
        assert asm.count(old) == 1, old
        asm = asm.replace(old, new)
    return re.sub(r"\bs[23]\b", lambda m: {"s2": OBJ_REG, "s3": TMP_REG}[m.group()], asm)


def build(cave=CAVE):
    code, labels = assemble(source(), cave)
    hook, _ = assemble(f"jal {cave:#x}\naddiu s1,v0,{signed_low(PAD_TABLE)}", HOOK)
    return code, struct.unpack("<2I", hook), labels


def pieces(ram, data):
    return L.pieces(LBA, ram, data)


def main():
    global LBA
    src, dst = sys.argv[1], sys.argv[2]
    assert os.path.abspath(src) != os.path.abspath(dst), "output must differ from the input"
    LBA, cnt = L.location(src)
    if cnt > SECTORS:                       # extended overlay: the routine goes into the extra sectors
        cave, room = EXT_CAVE, (cnt - SECTORS) * 2048
    else:                                   # original layout: the 572 padding bytes of the last sector
        cave, room = CAVE, CAVE_SIZE
    code, hook, labels = build(cave)
    assert len(code) <= room, f"routine is {len(code)} bytes, free space is {room}"
    print(f"routine: {len(code)} bytes at {cave:#x} (free {room}); hook at {HOOK:#x}; STSTATUS at LBA {LBA}, {cnt} sectors")
    plan = [("hook", HOOK, struct.pack("<2I", *hook), struct.pack("<2I", *HOOK_ORIG)),
            ("routine", cave, code, b"\0" * len(code))]
    with open(src, "rb") as f:
        for name, ram, new, orig in plan:
            for r, piece in pieces(ram, orig):
                f.seek(r)
                assert f.read(len(piece)) == piece, (
                    f"{name}: unexpected original bytes (is fast travel or another patch already using this space?); "
                    "nothing written")
    with open(src, "rb") as f, open(dst, "wb") as g:
        while chunk := f.read(1 << 24):
            g.write(chunk)
    with open(dst, "r+b") as g:
        for name, ram, new, orig in plan:
            for r, piece in pieces(ram, new):
                g.seek(r)
                g.write(piece)
    a, b = open(src, "rb").read(), bytearray(open(dst, "rb").read())
    for name, ram, new, orig in plan:
        for r, piece in pieces(ram, new):
            assert b[r:r + len(piece)] == piece
            b[r:r + len(piece)] = a[r:r + len(piece)]
    assert bytes(b) == a, "unexpected differences"
    print("OK: only the hook and the routine differ from the input")


if __name__ == "__main__":
    main()
