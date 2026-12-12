"""Advent of Code, Day 11.

Part 1: run the logistics software from item number 2026.

Part 2: count every location ID (starting accumulator value) that produces
2026.  Each instruction is either a translation or a reflection, guarded by
one comparison on the accumulator, so on any region where the guard does not
change the program acts as an affine map x -> +/-x + b.  We meet in the middle:
run a bounded number of instructions backward from the single target value,
where the preimage is a union of integer intervals, then push the remaining
prefix forward as affine pieces and count the overlaps.
"""

import re

INSTRUCTION = re.compile(
    r"^acc = (?P<body>.+?)(?: if acc (?P<op><|>) (?P<bound>-?\d+))?$"
)

REVERSE_INTERVAL_LIMIT = 5000


def parse(text):
    """Return (body, op, bound) triples; op and bound are None without a guard."""
    program = []
    for line in text.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        match = INSTRUCTION.match(line)
        if not match:
            raise ValueError(f"bad instruction: {line!r}")
        body = match["body"]
        op = match["op"]
        bound = int(match["bound"]) if match["bound"] is not None else None
        program.append((body, op, bound))
    return program


# ---------------------------------------------------------------------------
# Part 1
# ---------------------------------------------------------------------------


def run(program, acc):
    for body, op, bound in program:
        if op == "<" and not acc < bound:
            continue
        if op == ">" and not acc > bound:
            continue

        if body.startswith("acc + "):
            acc += int(body[len("acc + "):])
        else:
            x = int(body[: -len(" - acc")])
            acc = x - acc
    return acc


# ---------------------------------------------------------------------------
# Part 2
# ---------------------------------------------------------------------------


def merge_intervals(intervals):
    """Sort and merge an iterable of [lo, hi] integer intervals."""
    ordered = sorted((lo, hi) for lo, hi in intervals if lo <= hi)
    merged = []
    for lo, hi in ordered:
        if merged and lo <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


def reverse_step(intervals, body, op, bound):
    """Preimage of a union of intervals under one instruction."""
    if body.startswith("acc + "):
        shift = int(body[len("acc + "):])

        def inverse(lo, hi):
            return lo - shift, hi - shift
    else:
        constant = int(body[: -len(" - acc")])

        def inverse(lo, hi):
            return constant - hi, constant - lo

    result = []
    for lo, hi in intervals:
        inv_lo, inv_hi = inverse(lo, hi)

        if op is None:
            result.append((inv_lo, inv_hi))
        elif op == "<":
            # Applied where acc < bound; skipped where acc >= bound.
            result.append((inv_lo, min(inv_hi, bound - 1)))
            result.append((max(lo, bound), hi))
        else:
            # Applied where acc > bound; skipped where acc <= bound.
            result.append((max(inv_lo, bound + 1), inv_hi))
            result.append((lo, min(hi, bound)))
    return merge_intervals(result)


def split_point(program):
    """Reverse instructions from the end until the interval union is too big."""
    intervals = [(2026, 2026)]
    remaining = len(program)

    while remaining > 0:
        body, op, bound = program[remaining - 1]
        candidate = reverse_step(intervals, body, op, bound)
        if len(candidate) > REVERSE_INTERVAL_LIMIT:
            break
        intervals = candidate
        remaining -= 1

    return remaining, intervals


def apply_piece(piece, body):
    lo, hi, slope, offset = piece
    if body.startswith("acc + "):
        return lo, hi, slope, offset + int(body[len("acc + "):])
    constant = int(body[: -len(" - acc")])
    return lo, hi, -slope, constant - offset


def split_piece(piece, op, bound):
    """Split a piece into the part where the guard holds and where it fails."""
    lo, hi, slope, offset = piece

    if op is None:
        return (lo, hi), None

    if op == "<":
        if slope == 1:
            cut_hi = bound - offset - 1
            holds = (lo, min(hi, cut_hi) if hi is not None else cut_hi)
            fails = (max(lo, cut_hi + 1) if lo is not None else cut_hi + 1, hi)
        else:
            cut_lo = offset - bound + 1
            holds = (max(lo, cut_lo) if lo is not None else cut_lo, hi)
            fails = (lo, min(hi, cut_lo - 1) if hi is not None else cut_lo - 1)
    else:
        if slope == 1:
            cut_lo = bound - offset + 1
            holds = (max(lo, cut_lo) if lo is not None else cut_lo, hi)
            fails = (lo, min(hi, cut_lo - 1) if hi is not None else cut_lo - 1)
        else:
            cut_hi = offset - bound - 1
            holds = (lo, min(hi, cut_hi) if hi is not None else cut_hi)
            fails = (max(lo, cut_hi + 1) if lo is not None else cut_hi + 1, hi)

    def valid(part):
        part_lo, part_hi = part
        return part_lo is None or part_hi is None or part_lo <= part_hi

    return (holds if valid(holds) else None, fails if valid(fails) else None)


def forward_pieces(program):
    """Affine pieces for the accumulator after running the given prefix."""
    pieces = [(None, None, 1, 0)]

    for body, op, bound in program:
        next_pieces = []
        for piece in pieces:
            holds, fails = split_piece(piece, op, bound)
            slope, offset = piece[2], piece[3]
            if holds is not None:
                lo, hi = holds
                next_pieces.append(apply_piece((lo, hi, slope, offset), body))
            if fails is not None:
                lo, hi = fails
                next_pieces.append((lo, hi, slope, offset))

        next_pieces.sort(key=lambda p: float("-inf") if p[0] is None else p[0])
        merged = []
        for piece in next_pieces:
            if merged:
                prev = merged[-1]
                if (
                    prev[2] == piece[2]
                    and prev[3] == piece[3]
                    and prev[1] is not None
                    and piece[0] is not None
                    and prev[1] + 1 == piece[0]
                ):
                    merged[-1] = (prev[0], piece[1], prev[2], prev[3])
                    continue
            merged.append(piece)
        pieces = merged

    return pieces


def count_location_ids(program):
    prefix_length, target_intervals = split_point(program)
    pieces = forward_pieces(program[:prefix_length])

    total = 0
    for lo, hi, slope, offset in pieces:
        for target_lo, target_hi in target_intervals:
            if slope == 1:
                x_lo, x_hi = target_lo - offset, target_hi - offset
            else:
                x_lo, x_hi = offset - target_hi, offset - target_lo

            if lo is not None and x_lo < lo:
                x_lo = lo
            if hi is not None and x_hi > hi:
                x_hi = hi
            if x_lo <= x_hi:
                total += x_hi - x_lo + 1

    return total


# ---------------------------------------------------------------------------
# Tests and entry point
# ---------------------------------------------------------------------------


def test():
    example = """\
acc = acc + 48 if acc < 460
acc = 1538 - acc
acc = 2109 - acc if acc > 1055
acc = acc + 513
acc = acc + -8 if acc > 1554
acc = 3937 - acc
acc = 4773 - acc if acc > 2385
acc = acc + 1 if acc > 2380
acc = 4765 - acc if acc < 2382
acc = acc + -1 if acc < 2384
acc = 4769 - acc if acc < 2385
acc = acc + -359
"""
    program = parse(example)
    assert run(program, 2026) == 3545
    assert count_location_ids(program) == 40


if __name__ == "__main__":
    test()
    with open("input") as f:
        actual_input = f.read()
    program = parse(actual_input)

    print("Part 1:", run(program, 2026))
    print("Part 2:", count_location_ids(program))
