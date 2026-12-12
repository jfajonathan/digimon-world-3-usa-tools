import struct, sys

data = open(sys.argv[1], "rb").read()
user = b"".join(data[i + 24:i + 2072] for i in range(0, len(data), 2352))
BLOCK_U, BLOCK_R = 0x18D3C8, 0x80085010
R = ["zero","at","v0","v1","a0","a1","a2","a3","t0","t1","t2","t3","t4","t5","t6","t7",
     "s0","s1","s2","s3","s4","s5","s6","s7","t8","t9","k0","k1","gp","sp","fp","ra"]
word = lambda a: struct.unpack_from("<I", user, BLOCK_U + a - BLOCK_R)[0]

def dis(a):
    w = word(a)
    op, s, t, d, sh, fn = w >> 26, R[w >> 21 & 31], R[w >> 16 & 31], R[w >> 11 & 31], w >> 6 & 31, w & 63
    i = w & 0xFFFF
    si = i - 0x10000 if i & 0x8000 else i
    if w == 0: return "nop"
    if op == 0:
        if fn in (0, 2, 3): return f"{ {0:'sll',2:'srl',3:'sra'}[fn]} {d},{t},{sh}"
        if fn == 8: return f"jr {s}"
        if fn == 9: return f"jalr {s}"
        names = {0x21:"addu",0x23:"subu",0x2a:"slt",0x2b:"sltu",0x18:"mult",0x10:"mfhi",0x12:"mflo",0x24:"and",0x25:"or"}
        return f"{names.get(fn, hex(fn))} {d},{s},{t}"
    if op in (2, 3): return f"{'j' if op == 2 else 'jal'} {0x80000000 | (w & 0x3FFFFFF) << 2:08x}"
    if op in (4, 5): return f"{'beq' if op == 4 else 'bne'} {s},{t},{a + 4 + si*4:08x}"
    if op in (1, 6, 7): return f"branch{op} {s},{a + 4 + si*4:08x}"
    mem = {0x20:"lb",0x21:"lh",0x23:"lw",0x24:"lbu",0x25:"lhu",0x28:"sb",0x29:"sh",0x2b:"sw"}
    if op in mem: return f"{mem[op]} {t},{si}({s})"
    names = {9:"addiu",10:"slti",11:"sltiu",12:"andi",13:"ori",15:"lui"}
    return f"{names.get(op, hex(op))} {t},{s},{si}"

# function that contains the cheat address: walk back to the previous 'jr ra'
a = 0x800858D0
start = a
while word(start - 8) != 0x03E00008:
    start -= 4
print("function containing 0x800858D0 starts at", hex(start))
for x in range(start, 0x80085960, 4):
    print(f"{x:08x} {word(x):08x} {dis(x)}")
for name, target in (("exp function", start), ("0x80084230", 0x80084230)):
    jal = 0x0C000000 | (target >> 2 & 0x3FFFFFF)
    print("callers of", name, [hex(BLOCK_R + u - BLOCK_U) for u in range(BLOCK_U - 0x3000, BLOCK_U + 0x3000, 4)
                              if struct.unpack_from("<I", user, u)[0] == jal])
print("--- 0x80084230")
x = 0x80084230
while word(x) != 0x03E00008 and x < 0x80084330:
    print(f"{x:08x} {dis(x)}")
    x += 4
