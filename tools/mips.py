"""Minimal MIPS R3000 disassembler/assembler + helpers to read files from the disc image."""
import re, struct

REG = ["zero","at","v0","v1","a0","a1","a2","a3","t0","t1","t2","t3","t4","t5","t6","t7",
       "s0","s1","s2","s3","s4","s5","s6","s7","t8","t9","k0","k1","gp","sp","fp","ra"]
RIDX = {n: i for i, n in enumerate(REG)}
RIDX.update({"s8": 30, **{f"r{i}": i for i in range(32)}})

SPECIAL = {0x00: "sll", 0x02: "srl", 0x03: "sra", 0x04: "sllv", 0x06: "srlv", 0x07: "srav", 0x08: "jr", 0x09: "jalr",
           0x0C: "syscall", 0x10: "mfhi", 0x11: "mthi", 0x12: "mflo", 0x13: "mtlo", 0x18: "mult", 0x19: "multu",
           0x1A: "div", 0x1B: "divu", 0x20: "add", 0x21: "addu", 0x22: "sub", 0x23: "subu", 0x24: "and", 0x25: "or",
           0x26: "xor", 0x27: "nor", 0x2A: "slt", 0x2B: "sltu"}
IOPS = {0x08: "addi", 0x09: "addiu", 0x0A: "slti", 0x0B: "sltiu", 0x0C: "andi", 0x0D: "ori", 0x0E: "xori"}
MEMOPS = {0x20: "lb", 0x21: "lh", 0x22: "lwl", 0x23: "lw", 0x24: "lbu", 0x25: "lhu", 0x26: "lwr",
          0x28: "sb", 0x29: "sh", 0x2A: "swl", 0x2B: "sw", 0x2E: "swr"}


def sx(v, bits=16):
    return v - (1 << bits) if v >> (bits - 1) else v


def dis(w, pc):
    op, rs, rt, rd, sh, fn = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w >> 6 & 31, w & 63
    imm, R = w & 0xFFFF, REG
    if w == 0:
        return "nop"
    if op == 0:
        n = SPECIAL.get(fn, f".word {w:#x}")
        if fn in (0x00, 0x02, 0x03): return f"{n} {R[rd]},{R[rt]},{sh}"
        if fn in (0x04, 0x06, 0x07): return f"{n} {R[rd]},{R[rt]},{R[rs]}"
        if fn == 0x08: return f"jr {R[rs]}"
        if fn == 0x09: return f"jalr {R[rd]},{R[rs]}"
        if fn in (0x10, 0x12): return f"{n} {R[rd]}"
        if fn in (0x11, 0x13): return f"{n} {R[rs]}"
        if fn in (0x18, 0x19, 0x1A, 0x1B): return f"{n} {R[rs]},{R[rt]}"
        if fn == 0x0C: return "syscall"
        return f"{n} {R[rd]},{R[rs]},{R[rt]}"
    if op == 1:
        t = {0: "bltz", 1: "bgez", 16: "bltzal", 17: "bgezal"}.get(rt, f"regimm{rt}")
        return f"{t} {R[rs]},{pc + 4 + sx(imm) * 4:08x}"
    if op in (2, 3):
        return f"{'j' if op == 2 else 'jal'} {(pc & 0xF0000000) | (w & 0x3FFFFFF) << 2:08x}"
    if op in (4, 5):
        return f"{'beq' if op == 4 else 'bne'} {R[rs]},{R[rt]},{pc + 4 + sx(imm) * 4:08x}"
    if op in (6, 7):
        return f"{'blez' if op == 6 else 'bgtz'} {R[rs]},{pc + 4 + sx(imm) * 4:08x}"
    if op == 0x0F: return f"lui {R[rt]},{imm:#x}"
    if op in IOPS:
        return f"{IOPS[op]} {R[rt]},{R[rs]},{sx(imm) if op not in (0x0C, 0x0D, 0x0E) else hex(imm)}"
    if op in MEMOPS: return f"{MEMOPS[op]} {R[rt]},{sx(imm)}({R[rs]})"
    return f".word {w:#010x}"


def disasm(buf, base, start=None, end=None):
    start = base if start is None else start
    end = base + len(buf) if end is None else end
    for a in range(start, end, 4):
        w = struct.unpack_from("<I", buf, a - base)[0]
        yield a, w, dis(w, a)


# ---------------------------------------------------------------- assembler (subset)
def _reg(s): return RIDX[s.strip().lstrip("$")]
def _num(s): return int(s, 0)


def assemble(lines, org, extern=None):
    """lines: asm text; labels 'name:'; branches/jumps may use labels or absolute numbers."""
    labels, items, pc = dict(extern or {}), [], org
    for raw in lines.splitlines():
        s = raw.split("#")[0].strip()
        if not s: continue
        while ":" in s and re.match(r"^\w+:", s):
            lab, s = s.split(":", 1)
            labels[lab] = pc
            s = s.strip()
        if not s: continue
        items.append((pc, s))
        pc += 4
    out = bytearray()
    for pc, s in items:
        m = s.split(None, 1)
        op, args = m[0], [a.strip() for a in m[1].split(",")] if len(m) > 1 else []
        tgt = lambda a: labels[a] if a in labels else _num(a)
        def mem(a):
            mm = re.match(r"^(-?\w+)\((\w+)\)$", a)
            return _num(mm.group(1)), _reg(mm.group(2))
        if op == "nop": w = 0
        elif op == ".word": w = _num(args[0])
        elif op == "move": w = 0x21 | _reg(args[0]) << 11 | _reg(args[1]) << 21
        elif op == "li": w = 0x24000000 | _reg(args[0]) << 16 | (_num(args[1]) & 0xFFFF)
        elif op in ("addu", "subu", "and", "or", "xor", "slt", "sltu", "nor"):
            f = {v: k for k, v in SPECIAL.items()}[op]
            w = f | _reg(args[0]) << 11 | _reg(args[1]) << 21 | _reg(args[2]) << 16
        elif op in ("sllv", "srlv", "srav"):
            f = {v: k for k, v in SPECIAL.items()}[op]
            w = f | _reg(args[0]) << 11 | _reg(args[1]) << 16 | _reg(args[2]) << 21
        elif op in ("mult", "div"):
            w = {"mult": 0x18, "div": 0x1A}[op] | _reg(args[0]) << 21 | _reg(args[1]) << 16
        elif op in ("mfhi", "mflo"):
            w = {"mfhi": 0x10, "mflo": 0x12}[op] | _reg(args[0]) << 11
        elif op == "b":
            w = 4 << 26 | ((tgt(args[0]) - pc - 4) >> 2 & 0xFFFF)
        elif op in ("sll", "srl", "sra"):
            f = {v: k for k, v in SPECIAL.items()}[op]
            w = f | _reg(args[0]) << 11 | _reg(args[1]) << 16 | _num(args[2]) << 6
        elif op == "jr": w = 0x08 | _reg(args[0]) << 21
        elif op == "jalr": w = 0x09 | _reg(args[0]) << 21 | 31 << 11
        elif op in ("j", "jal"):
            w = (2 if op == "j" else 3) << 26 | (tgt(args[0]) >> 2 & 0x3FFFFFF)
        elif op in ("beq", "bne"):
            w = (4 if op == "beq" else 5) << 26 | _reg(args[0]) << 21 | _reg(args[1]) << 16 | ((tgt(args[2]) - pc - 4) >> 2 & 0xFFFF)
        elif op in ("beqz", "bnez"):
            w = (4 if op == "beqz" else 5) << 26 | _reg(args[0]) << 21 | ((tgt(args[1]) - pc - 4) >> 2 & 0xFFFF)
        elif op in ("blez", "bgtz"):
            w = (6 if op == "blez" else 7) << 26 | _reg(args[0]) << 21 | ((tgt(args[1]) - pc - 4) >> 2 & 0xFFFF)
        elif op in ("bltz", "bgez"):
            w = 1 << 26 | _reg(args[0]) << 21 | (0 if op == "bltz" else 1) << 16 | ((tgt(args[1]) - pc - 4) >> 2 & 0xFFFF)
        elif op == "lui": w = 0x0F << 26 | _reg(args[0]) << 16 | (_num(args[1]) & 0xFFFF)
        elif op in {v: k for k, v in IOPS.items()}:
            f = {v: k for k, v in IOPS.items()}[op]
            w = f << 26 | _reg(args[1]) << 21 | _reg(args[0]) << 16 | (tgt(args[2]) & 0xFFFF)
        elif op in {v: k for k, v in MEMOPS.items()}:
            f = {v: k for k, v in MEMOPS.items()}[op]
            off, base = mem(args[1])
            w = f << 26 | base << 21 | _reg(args[0]) << 16 | (off & 0xFFFF)
        else:
            raise ValueError(f"cannot assemble: {s}")
        out += struct.pack("<I", w & 0xFFFFFFFF)
    return bytes(out), labels


# ---------------------------------------------------------------- disc helpers
class Disc:
    def __init__(self, path):
        self.f = open(path, "rb")

    def read(self, lba, size):
        out = bytearray()
        for i in range((size + 2047) // 2048):
            self.f.seek((lba + i) * 2352 + 24)
            out += self.f.read(2048)
        return bytes(out[:size])


FILES = {"STSTATUS": (897, 99780), "STGDGLAB": (802, 53644), "STFGTREP": (789, 25932), "SDIGIEDT": (672, 13580)}
