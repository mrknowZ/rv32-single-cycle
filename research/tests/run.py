"""Compare RV32I retirement, store bytes and traps against a Python model."""
from itertools import zip_longest
from pathlib import Path
import random
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MASK = 0xffffffff
REG = "ADD SLL SLT SLTU XOR SRL OR AND SUB SRA".split()
IMM = "ADDI SLLI SLTI SLTIU XORI SRLI ORI ANDI SRAI".split()
BRANCH = {"BEQ": 0, "BNE": 1, "BLT": 4, "BGE": 5, "BLTU": 6, "BGEU": 7}
LOAD = {"LB": 0, "LH": 1, "LW": 2, "LBU": 4, "LHU": 5}
STORE = {"SB": 0, "SH": 1, "SW": 2}
SYSTEM = {"FENCE": 0x0ff0000f, "ECALL": 0x73, "EBREAK": 0x100073}
ISA = set(REG + IMM + list(BRANCH) + list(LOAD) + list(STORE) + list(SYSTEM)
          + ["JAL", "JALR", "AUIPC", "LUI"])


def encode(op, d=0, a=0, b=0):
    """Tuples use rd, rs1, rs2/imm. Stores and branches use rs2, rs1, offset."""
    if op == "RAW":
        return d
    if op in SYSTEM:
        return SYSTEM[op]
    if op in ("LUI", "AUIPC"):
        return (a << 12) | (d << 7) | (0x37 if op == "LUI" else 0x17)
    if op == "JAL":
        return (((a >> 20) & 1) << 31 | ((a >> 1) & 1023) << 21 |
                ((a >> 11) & 1) << 20 | (a & 0xff000) | d << 7 | 0x6f)
    if op in BRANCH:
        return (((b >> 12) & 1) << 31 | ((b >> 5) & 63) << 25 | d << 20 |
                a << 15 | BRANCH[op] << 12 | ((b >> 1) & 15) << 8 |
                ((b >> 11) & 1) << 7 | 0x63)
    if op in STORE:
        return (((b >> 5) & 127) << 25 | d << 20 | a << 15 |
                STORE[op] << 12 | (b & 31) << 7 | 0x23)
    base = a << 15 | d << 7
    if op in LOAD or op == "JALR":
        return (b & 4095) << 20 | base | LOAD.get(op, 0) << 12 | (0x67 if op == "JALR" else 3)
    if op in REG + IMM:
        kind = op.replace("I", "") if op in IMM else op
        f3 = {"SUB": 0, "SRA": 5}.get(kind, REG.index(kind))
        high = 1 << 30 if kind in ("SUB", "SRA") else 0
        return high | (b & 4095) << 20 | base | f3 << 12 | (0x13 if op in IMM else 0x33)
    raise ValueError(op)


def signed(x):
    return x if x < 2**31 else x - 2**32


def reference(program):
    """Execute symbolic instructions without decoding their machine words."""
    r, mem, pc = [0] * 32, bytearray(4096), 0
    events, stores, seen = [], [], set()
    for _ in range(2000):
        ins = program[pc // 4]
        op, d, a, b = ins + (0,) * (4 - len(ins))
        seen.add(op)
        nxt, rd, value = pc + 4, d, 0
        cause = {"ECALL": 11, "EBREAK": 3, "RAW": 2}.get(op)
        if op in REG + IMM:
            x, y = r[a], (b & MASK) if op in IMM else r[b]
            kind = op.replace("I", "") if op in IMM else op
            value = {"ADD": x+y, "SUB": x-y, "SLL": x << (y & 31),
                     "SRL": x >> (y & 31), "SRA": signed(x) >> (y & 31),
                     "SLT": signed(x) < signed(y), "SLTU": x < y,
                     "XOR": x ^ y, "OR": x | y, "AND": x & y}[kind]
        elif op in ("AUIPC", "LUI"):
            value = (a << 12) + (pc if op == "AUIPC" else 0)
        elif op in LOAD or op in STORE:
            addr = (r[a] + b) & MASK
            size = {"B": 1, "H": 2, "W": 4}[op[1]]
            assert 0 <= addr <= len(mem) - size
            if addr % size:
                cause = 4 if op in LOAD else 6
            elif op in LOAD:
                value = int.from_bytes(mem[addr:addr+size], "little", signed=not op.endswith("U"))
            else:
                rd = 0
                for i in range(size):
                    mem[addr+i] = (r[d] >> (8*i)) & 255
                    stores.append(("S", addr+i, mem[addr+i]))
        elif op in BRANCH:
            x, y, rd = r[a], r[d], 0
            taken = {"BEQ": x == y, "BNE": x != y, "BLT": signed(x) < signed(y),
                     "BGE": signed(x) >= signed(y), "BLTU": x < y, "BGEU": x >= y}[op]
            if taken:
                nxt = pc + b
        elif op in ("JAL", "JALR"):
            value = pc + 4
            nxt = pc + a if op == "JAL" else (r[a] + b) & ~1
        if nxt % 4:
            cause = 0
        if cause is not None:
            events.append(("T", pc, encode(*ins), cause))
            return events, stores, seen
        if rd:
            r[rd] = value & MASK
        events.append(("R", pc, encode(*ins), rd, r[rd]))
        pc = nxt & MASK
    raise AssertionError("Reference failed to terminate")


def programs():
    stop = ("EBREAK",)
    poison = ("SW", 1, 0, 128)
    yield "alu", [
        ("LUI", 1, 0x80000), ("ADDI", 2, 0, -1), ("ADDI", 0, 0, 5),
        ("ADDI", 3, 0, 1), ("AUIPC", 4, 0x12345), ("ADD", 5, 2, 3),
        ("ADD", 5, 5, 3), ("ADD", 5, 5, 5), ("SUB", 6, 0, 1),
        *[(op, 7, 1, 2) for op in REG],
        *[(op, 8, 1, 31 if op in ("SLLI", "SRLI", "SRAI") else -2048) for op in IMM],
        ("FENCE",), ("ECALL",), poison,
    ]
    memory = [("ADDI", 1, 0, 128), ("LUI", 2, 0x80ff8), ("ADDI", 2, 2, 127),
              ("SW", 2, 1, -4), ("LW", 3, 1, -4), ("SW", 3, 1, 0),
              ("LW", 4, 1, 0), ("ADD", 4, 4, 3)]
    for lane in range(4):
        memory += [("SB", 2, 1, lane), ("LB", 5, 1, lane), ("LBU", 6, 1, lane),
                   ("SRLI", 2, 2, 8)]
    for lane in [0, 2]:
        memory += [("SH", 3, 1, lane), ("LH", 5, 1, lane), ("LHU", 6, 1, lane)]
    yield "memory", memory + [("LW", 7, 1, 0), ("BNE", 0, 7, 8), poison, stop, poison]
    branches = [("ADDI", 1, 0, -1), ("ADDI", 2, 0, 1)]
    for op in BRANCH:
        for lhs, rhs in [(1, 1), (1, 2), (2, 1)]:
            branches += [(op, rhs, lhs, 8), ("ADDI", 10, 10, 1)]
    yield "branches", branches + [("BNE", 0, 0, 2), ("ADDI", 3, 0, 5),
                                   ("ADDI", 3, 3, -1), ("BNE", 0, 3, -4), stop, poison]
    yield "links", [
        ("JAL", 1, 12), poison, ("RAW", 0), ("ADDI", 2, 1, 25),
        ("JALR", 2, 2, 0), poison, ("RAW", 0), ("ADD", 3, 2, 1),
        ("JAL", 0, 8), poison, stop, poison,
    ]
    for name, fault in [
        ("jal", ("JAL", 1, 2)), ("jalr", ("JALR", 1, 0, 3)),
        ("beq", ("BEQ", 0, 0, 2)), ("lw", ("LW", 0, 0, 1)),
        ("lh", ("LH", 1, 0, 3)), ("sh", ("SH", 1, 0, 1)),
        ("sw", ("SW", 1, 0, 2)), ("illegal", ("RAW", 0xffffffff)),
        ("mul", ("RAW", 0x021080b3)), ("shift", ("RAW", 0x40109093)),
        ("reserved-branch", ("RAW", 0x00002063)),
    ]:
        yield "trap-" + name, [("ADDI", 1, 0, 9), ("SW", 1, 0, 16), fault, poison, stop]

    rng = random.Random(0x32)
    seq = [("ADDI", i, 0, rng.randrange(-2048, 2048)) for i in range(1, 9)]
    for _ in range(500):
        op = rng.choice(REG + IMM + list(LOAD) + list(STORE))
        d, a, b = (rng.randrange(9) for _ in range(3))
        if op in LOAD or op in STORE:
            align = {"B": 1, "H": 2, "W": 4}[op[1]]
            a, b = 0, rng.randrange(0, 16, align)
        elif op in IMM:
            b = rng.randrange(32) if op in ("SLLI", "SRLI", "SRAI") else rng.randrange(-2048, 2048)
        seq.append((op, d, a, b))
    yield "seed-0x32", seq + [stop, poison]


def timing_probes():
    """Last instruction consumes a result. Delays are extra cycles before it retires."""
    first = ("ADDI", 1, 0, 7)
    other = ("ADDI", 2, 0, 4)
    read = ("ADDI", 3, 1, 2)
    load = ("LW", 1, 0, 0)  # zero, distinct from the previous write to x1
    # Delay order: single, interlocked, full bypass, MEM-only bypass.
    yield "adjacent", [first, read], (0, 2, 0, 0)
    yield "distance-two", [first, other, read], (0, 1, 0, 1)
    yield "load-use", [first, load, read], (0, 2, 1, 2)
    yield "load-gap", [first, load, other, read], (0, 1, 0, 1)
    yield "shadowed-load", [load, first, read], (0, 2, 0, 0)
    # A wait for one source moves the other producer from EX to MEM.
    yield "two-sources", [first, other, ("SUB", 3, 1, 2)], (0, 2, 0, 2)
    yield "store-data", [first, ("SW", 1, 0, 8)], (0, 2, 0, 0)
    # Stale x1 would take the branch and skip EBREAK.
    yield "branch-input", [first, ("BEQ", 1, 0, 8)], (0, 2, 0, 0)


def run(binary, case, insns, expected_cycles=None):
    events, stores, seen = reference(insns)
    image = "".join(f"{encode(*i):08x}\n" for i in insns) + "@3ff\n00000000\n"
    (binary.parent / "program.mem").write_text(image, encoding="ascii")
    result = subprocess.run(["vvp", binary], cwd=binary.parent, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
    if result.returncode:
        raise RuntimeError(f"{case}\n{result.stdout[-1000:]}")
    observed, writes, cycles = [], [], []
    for line in result.stdout.splitlines():
        if line.startswith("C "):
            cycles.append(int(line.split()[1]))
        if line.startswith(("R ", "T ", "S ")):
            kind, *fields = line.split()
            record = (kind, *(int(f, 16) for f in fields))
            (writes if kind == "S" else observed).append(record)
    for expected, actual in [(events, observed), (stores, writes)]:
        for n, (want, got) in enumerate(zip_longest(expected, actual)):
            if want != got:
                raise AssertionError(f"{binary.name} {case} entry {n}: expected {want}, got {got}")
    if expected_cycles is not None and cycles != expected_cycles:
        raise AssertionError(f"{binary.name} {case}: cycles {cycles}, expected {expected_cycles}")
    return seen, len(events) - 1, len(stores)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        for variant in range(4):
            binary = Path(tmp).resolve() / f"variant{variant}.vvp"
            subprocess.run(["iverilog", "-g2012", "-s", "isa_tb", f"-Pisa_tb.VARIANT={variant}",
                            "-o", binary, *sorted((HERE.parent / "rtl").glob("*.sv")),
                            HERE / "isa_tb.sv"], check=True)
            smoke = binary.with_suffix(".reset.vvp")
            subprocess.run(["iverilog", "-g2012", "-s", "smoke", f"-Psmoke.VARIANT={variant}",
                            "-o", smoke, *sorted((HERE.parent / "rtl").glob("*.sv")),
                            HERE / "reset_tb.sv"], check=True)
            subprocess.run(["vvp", smoke], check=True, timeout=30, cwd=smoke.parent)
            covered, retires, writes = set(), 0, 0
            for count, (name, insns) in enumerate(programs(), 1):
                seen, n, w = run(binary, name, insns)
                covered.update(seen)
                retires += n
                writes += w
            assert len(ISA) == 40 and ISA <= covered, ISA - covered
            print(f"PASS variant {variant}: {count} programs, 40 RV32I mnemonics, "
                  f"{retires} retirements, {writes} store bytes, {count} traps")
            for n, (name, instructions, delays) in enumerate(timing_probes(), 1):
                fill = 4 if variant else 0
                expected = [fill + i + 1 for i in range(len(instructions))]
                expected[-1] += delays[variant]
                run(binary, name, instructions + [("EBREAK",)], expected)
            print(f"PASS variant {variant}: {n} dependency timing probes")


if __name__ == "__main__":
    main()
