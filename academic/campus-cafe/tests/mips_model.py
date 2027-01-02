"""Small test-only source interpreter for the exact MIPS subset used here.

Not a general assembler, machine-code emulator, or substitute for MARS.
Models 32-bit registers, memory, control flow and relevant MARS console calls.
"""
import ast
import re
from collections import deque
from pathlib import Path

MASK = 0xFFFFFFFF
REGS = {"zero", "v0", "v1", "a0", "a1", "s0", "s1", "ra",
        *(f"t{i}" for i in range(10))}
CONTROL = {"beq", "bne", "j", "jal", "jr"}
OPS = CONTROL | {"nop", "li", "la", "move", "addiu", "addu", "subu",
                 "sll", "sltu", "sltiu", "lw", "lbu", "multu", "divu",
                 "mflo", "syscall"}


class SourceModel:
    def __init__(self, path: Path):
        self.labels = {}
        self.data = bytearray()
        self.code = []
        section = None
        for n, raw in enumerate(path.read_text().splitlines(), 1):
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            if line in {".data", ".text"}:
                section = line
                continue
            if line.startswith(".globl "):
                continue
            if ":" in line:
                label, line = line.split(":", 1)
                label, line = label.strip(), line.strip()
                if label in self.labels:
                    raise ValueError(f"duplicate label {label}")
                self.labels[label] = (section, len(self.data) if section == ".data" else len(self.code))
            if not line:
                continue
            opcode, *rest = line.split(maxsplit=1)
            arg = rest[0] if rest else ""
            if section == ".data":
                if opcode == ".asciiz":
                    self.data.extend(ast.literal_eval(arg).encode("ascii") + b"\0")
                elif opcode == ".align":
                    self.data.extend(b"\0" * (-len(self.data) % (1 << int(arg))))
                elif opcode == ".space":
                    self.data.extend(b"\0" * int(arg))
                elif opcode == ".word":
                    for word in arg.split(","):
                        self.data.extend(int(word).to_bytes(4, "little"))
                else:
                    raise ValueError(f"unsupported directive at {n}")
            elif section == ".text":
                if opcode not in OPS:
                    raise ValueError(f"unsupported opcode {opcode} at {n}")
                args = [a.strip() for a in arg.split(",")] if arg else []
                self.code.append((opcode, args))
            else:
                raise ValueError(f"missing section at {n}")
        for i, (op, args) in enumerate(self.code):
            if op in {"beq", "bne", "j", "jal"}:
                self.address(args[-1], ".text")
            elif op == "la":
                self.address(args[-1], ".data")
            if op in CONTROL:
                if i + 1 >= len(self.code) or self.code[i + 1] != ("nop", []):
                    raise ValueError(f"control transfer without explicit nop at {i}")

    def address(self, label, segment):
        actual, value = self.labels[label]
        if actual != segment:
            raise ValueError(f"wrong segment for {label}")
        return value

    def run(self, lines, *, delayed=False, max_steps=200000):
        lines = deque(lines)
        mem = bytearray(self.data)
        reg = dict.fromkeys(REGS, 0)
        lo = 0
        hi = 0
        pc = self.address("main", ".text")
        output = []
        pending = None

        def read(name):
            if not name.startswith("$"):
                raise ValueError(name)
            return reg[name[1:]]

        def write(name, value):
            if not name.startswith("$") or name[1:] not in reg:
                raise ValueError(name)
            if name != "$zero":
                reg[name[1:]] = value & MASK

        def address(expr):
            m = re.fullmatch(r"(-?\d+)\((\$\w+)\)", expr)
            if not m:
                raise ValueError(expr)
            return (int(m[1]) + read(m[2])) & MASK

        def check_range(p, n):
            if not 0 <= p <= len(mem) - n:
                raise ValueError("out-of-bounds memory")

        for _ in range(max_steps):
            if not 0 <= pc < len(self.code):
                raise ValueError(f"PC out of range: {pc}")
            op, a = self.code[pc]
            next_pc = pc + 1
            transfer = None
            if op == "li":
                write(a[0], int(a[1]))
            elif op == "la":
                write(a[0], self.address(a[1], ".data"))
            elif op == "move":
                write(a[0], read(a[1]))
            elif op == "addiu":
                write(a[0], read(a[1]) + int(a[2]))
            elif op == "addu":
                write(a[0], read(a[1]) + read(a[2]))
            elif op == "subu":
                write(a[0], read(a[1]) - read(a[2]))
            elif op == "sll":
                write(a[0], read(a[1]) << int(a[2]))
            elif op == "sltu":
                write(a[0], int(read(a[1]) < read(a[2])))
            elif op == "sltiu":
                write(a[0], int(read(a[1]) < (int(a[2]) & MASK)))
            elif op in {"lw", "lbu"}:
                p = address(a[1])
                size = 4 if op == "lw" else 1
                check_range(p, size)
                if p % size:
                    raise ValueError("unaligned memory load")
                write(a[0], int.from_bytes(mem[p:p+size], "little"))
            elif op == "divu":
                numerator, divisor = map(read, a)
                if not divisor:
                    raise ZeroDivisionError()
                lo, hi = divmod(numerator, divisor)
            elif op == "multu":
                product = read(a[0]) * read(a[1])
                lo, hi = product & MASK, product >> 32
            elif op == "mflo":
                write(a[0], lo)
            elif op in {"beq", "bne"}:
                equal = read(a[0]) == read(a[1])
                if equal == (op == "beq"):
                    transfer = self.address(a[2], ".text")
            elif op in {"j", "jal"}:
                if op == "jal":
                    write("$ra", pc + (2 if delayed else 1))
                transfer = self.address(a[0], ".text")
            elif op == "jr":
                transfer = read(a[0])
            elif op == "syscall":
                service = reg["v0"]
                if service == 4:
                    start = reg["a0"]
                    check_range(start, 1)
                    stop = mem.index(0, start)
                    output.append(mem[start:stop].decode("ascii"))
                elif service == 1:
                    n = reg["a0"]
                    output.append(str(n if n < 2**31 else n - 2**32))
                elif service == 8:
                    if not lines:
                        raise ValueError("test ran out of input; finish with item 0")
                    p, size = reg["a0"], reg["a1"]
                    check_range(p, size)
                    # MARS line-based console model: remove the line ending,
                    # truncate at n-1, append LF only when space remains.
                    s = lines.popleft().encode("utf-8")[:size-1]
                    if len(s) < size-1:
                        s += b"\n"
                    s += b"\0"
                    mem[p:p+len(s)] = s
                elif service == 10:
                    if lines:
                        raise ValueError("unexpected early exit with unconsumed input")
                    return "".join(output)
                else:
                    raise ValueError(f"unsupported syscall {service}")
            elif op != "nop":
                raise ValueError(op)

            if pending is not None:
                if op != "nop":
                    raise ValueError("unexpected non-nop delay slot")
                next_pc = pending
                pending = None
            elif transfer is not None:
                if delayed:
                    pending = transfer
                else:
                    next_pc = transfer
            pc = next_pc
        raise RuntimeError("instruction budget exceeded")
