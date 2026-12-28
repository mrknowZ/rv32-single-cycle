"""Small RV32I kernels and independent software results. No assembler required."""
from dataclasses import dataclass


@dataclass
class Workload:
    name: str
    code: list
    initial: bytes
    expected: bytes
    retired: int
    items: int


def imm(rd, rs, value, funct3=0, opcode=0x13):
    assert -2048 <= value <= 2047
    return ((value & 4095) << 20 | rs << 15 | funct3 << 12 | rd << 7 | opcode)


def lbu(rd, rs, offset):
    return imm(rd, rs, offset, 4, 0x03)


def add(rd, rs1, rs2, subtract=False):
    return (subtract << 30 | rs2 << 20 | rs1 << 15 | rd << 7 | 0x33)


def store(src, base, offset, byte=False):
    f3 = 0 if byte else 2
    return ((offset & 0xfe0) << 20 | src << 20 | base << 15 |
            f3 << 12 | (offset & 31) << 7 | 0x23)


def branch(rs1, rs2, displacement, funct3):
    assert displacement % 4 == 0 and -4096 <= displacement < 4096
    n = displacement & 0x1fff
    return ((n >> 12) << 31 | (n & 0x7e0) << 20 | rs2 << 20 | rs1 << 15 |
            funct3 << 12 | (n & 30) << 7 | (n & 0x800) >> 4 | 0x63)


def additions(lanes):
    # The same instruction mix with either a serial or interleaved dependency.
    code = [imm(i, 0, 0) for i in range(1, 9)]
    for step in range(128):
        rd = 1 + step % lanes
        code.append(imm(rd, rd, 1))
    code.extend(store(i + 1, 0, i * 4) for i in range(8))
    values = [128 // lanes] * lanes + [0] * (8 - lanes)
    expected = b"".join(n.to_bytes(4, "little") for n in values)
    return Workload("chain" if lanes == 1 else "independent", code,
                    bytes(32), expected, len(code), 128)


def frame_sad():
    # Sum of absolute differences between two 8 x 8 grayscale blocks.
    a = bytes((37 * i + 11) % 256 for i in range(64))
    b = bytes((13 * i + 83) % 256 for i in range(64))
    total = sum(abs(x - y) for x, y in zip(a, b))
    negations = sum(x < y for x, y in zip(a, b))
    code = [
        imm(1, 0, 0), imm(2, 0, 0), imm(6, 0, 64),
        lbu(3, 1, 0), lbu(4, 1, 64),
        add(5, 3, 4, subtract=True),
        branch(5, 0, 8, 5),             # bge x5,x0,skip_negate
        add(5, 0, 5, subtract=True),
        add(2, 2, 5), imm(1, 1, 1),
        branch(1, 6, -28, 1),           # bne x1,x6,loop
        store(2, 0, 128),
    ]
    return Workload("frame_sad", code, a+b, a+b+total.to_bytes(4, "little"),
                    3 + 7*64 + negations + 1, 64)


def smooth3():
    # Three-tap binomial filter with rounding and a separate output buffer.
    src = bytes((i*i + 29*i + 3) % 256 for i in range(66))
    out = bytes((a + 2*b + c + 2) // 4 for a, b, c in zip(src, src[1:], src[2:]))
    code = [
        imm(1, 0, 0), imm(6, 0, 64),
        lbu(3, 1, 0), lbu(4, 1, 1), lbu(5, 1, 2),
        add(3, 3, 5), add(3, 3, 4), add(3, 3, 4),
        imm(3, 3, 2), imm(3, 3, 2, 5),  # addi followed by srli
        store(3, 1, 128, byte=True),
        imm(1, 1, 1), branch(1, 6, -40, 1),
    ]
    return Workload("smooth3", code, src, src.ljust(128, b"\0") + out,
                    2 + 11*64, 64)


def workloads():
    return [additions(1), additions(8), frame_sad(), smooth3()]
