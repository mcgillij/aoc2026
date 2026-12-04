COLORS = "roygbv"


def min_instructions(barcode):
    """Fewest instructions = smallest k such that repeating a k-color
    sequence matches all known positions (i % k classes must be consistent)."""
    n = len(barcode)
    for k in range(1, n + 1):
        # residue class representative char for each k (None = unconstrained)
        rep = [None] * k
        ok = True
        for i, c in enumerate(barcode):
            if c == "?":
                continue
            r = i % k
            if rep[r] is None:
                rep[r] = c
            elif rep[r] != c:
                ok = False
                break
        if ok:
            return k
    return n


def min_instructions_big(barcode):
    """Same as min_instructions but fast for very long barcodes.

    Each position is an 8-bit lane in a big int: a known color is its own
    single bit, '?' is 0xFF (AND-neutral).  For a candidate period k, all
    positions in a residue class mod k must share one color or be wildcards,
    i.e. ANDing the whole chain must not reach 0.  Lane r of (I >> 8*s*k)
    holds position r + s*k, so ANDing those over s covers each chain; the
    result is 0 in lane r exactly when chain r has two different colors.

    A cheap pre-filter rejects most k first: positions k apart conflict
    iff their lanes AND to 0.
    """
    n = len(barcode)
    lane = {"?": 0xFF}
    lane.update({c: 1 << i for i, c in enumerate(COLORS)})
    I = int.from_bytes(bytes(lane.get(c, 0xFF) for c in barcode), "little")
    # pad with 0xFF lanes so shifts reaching past the end stay neutral
    J = I | (((1 << (16 * n)) - 1) ^ ((1 << (8 * n)) - 1))

    def any_set(x):
        x |= x >> 1
        x |= x >> 2
        x |= x >> 4
        return x  # bit 0 of each 8-bit lane: set iff lane was nonzero

    for k in range(1, n + 1):
        # pre-filter: direct conflicts between positions i and i + k
        lanes = n - k
        if lanes:
            p = (I >> (8 * k)) & (I & ((1 << (8 * lanes)) - 1))
            if (any_set(p) & (((1 << (8 * lanes)) - 1) // 255)) != (
                (1 << (8 * lanes)) - 1
            ) // 255:
                continue
        # exact check: AND each residue chain mod k over lanes 0..k-1
        a = J & ((1 << (8 * k)) - 1)
        s = k
        while s < n:
            a &= J >> (8 * s)
            s += k
        low = ((1 << (8 * k)) - 1) // 255  # 0x01 in each of the k lanes
        if (any_set(a) & low) == low:
            return k
    return n


EXAMPLE = """rro??
?g
?g???
??r?????
??g?
??
yy?v?o
???v
b?g??
?y??v?or
????r?o
??
?????
?r??v?r
"""


def test():
    expected = [3, 2, 5, 4, 1, 1]
    lines = [line for line in """rgbrgbrgbr
?rv
o??v???y
??bg?v??
??b?????
???
""".splitlines() if line]
    got = [min_instructions(line) for line in lines]
    assert got == expected, f"expected {expected}, got {got}"
    assert sum(got) == 16

    # part 2 example
    long_barcode = "".join(line for line in EXAMPLE.splitlines() if line)
    assert min_instructions_big(long_barcode) == 16

    # both implementations agree on the real part-1 lines
    with open("input") as f:
        actual_input = f.read()
    barcodes = [line for line in actual_input.splitlines() if line]
    for b in barcodes:
        assert min_instructions(b) == min_instructions_big(b), b

    # randomized cross-check, including wildcard-gap cases like "a?b"
    import random

    random.seed(2026)
    for trial in range(2000):
        length = random.randint(1, 12)
        alphabet = COLORS + "?"
        b = "".join(random.choice(alphabet) for _ in range(length))
        assert min_instructions(b) == min_instructions_big(b), (b, b)
    print("tests passed")


if __name__ == "__main__":
    test()
    with open("input") as f:
        actual_input = f.read()
    barcodes = [line for line in actual_input.splitlines() if line]
    part1 = sum(min_instructions(b) for b in barcodes)
    long_barcode = "".join(barcodes)
    part2 = min_instructions_big(long_barcode)
    print("part 1:", part1)
    print("part 2:", part2)
