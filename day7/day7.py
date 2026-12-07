"""Advent of Code 2026, Day 7 - Lava Flows.

Part 1: resolve the SHOVEL location from chained location instructions.
Part 2: resolve the location X, which is never defined directly -- it only
appears as a dependency of another location (e.g. "FKN is between FSWWJM
and X"), so the constraint system must be solved as linear equations.

The three rule kinds are all linear per axis:
    X is at a,b          ->  X = a            / X = b
    Y is dx,dy from X    ->  Y - X = dx      / Y - X = dy
    Z is between X and Y ->  2Z - X - Y = 0  (both axes)

Propagation resolves most locations; the rest form small cyclic clusters
(pinned via duplicate definitions of the same location). Those are solved
exactly with Gaussian elimination mod a large prime -- all coordinates are
integers well below p, so the modular solution recovers them exactly.
"""

import re

RULE_RE = re.compile(
    r"^(\w+) is "
    r"(?:at (-?\d+),(-?\d+)"
    r"|([+-]?\d+),([+-]?\d+) from (\w+)"
    r"|between (\w+) and (\w+))$"
)

MOD = (1 << 61) - 1  # Mersenne prime


def parse(text):
    rules = []  # (name, kind, args)
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = RULE_RE.match(line)
        if not m:
            raise ValueError(f"unparsable line: {line!r}")
        name = m.group(1)
        if m.group(2) is not None:
            rules.append((name, "at", (int(m.group(2)), int(m.group(3)))))
        elif m.group(4) is not None:
            rules.append(
                (name, "from", (int(m.group(4)), int(m.group(5)), m.group(6)))
            )
        else:
            rules.append((name, "between", (m.group(7), m.group(8))))
    return rules


def resolve(rules):
    """Resolve every location that propagation can reach."""
    known = {}
    pending = list(rules)
    progress = True
    while progress:
        progress = False
        rest = []
        for name, kind, args in pending:
            if kind == "at":
                x, y = args
            elif kind == "from":
                dx, dy, base = args
                if base not in known:
                    rest.append((name, kind, args))
                    continue
                bx, by = known[base]
                x, y = bx + dx, by + dy
            else:  # between
                a, b = args
                if a not in known or b not in known:
                    rest.append((name, kind, args))
                    continue
                ax, ay = known[a]
                bx, by = known[b]
                x, y = (ax + bx) // 2, (ay + by) // 2
            if name in known and known[name] != (x, y):
                raise ValueError(f"conflict for {name}: {known[name]} vs {(x, y)}")
            if name not in known:
                progress = True
            known[name] = (x, y)
        pending = rest
    return known


def _equations(rules, known, axis):
    """One linear equation per rule per axis: (coeffs, rhs) over unknowns."""
    for name, kind, args in rules:
        c, rhs = {}, 0
        if kind == "at":
            c[(name, axis)] = 1
            rhs = args[axis] % MOD
        elif kind == "from":
            c[(name, axis)] = 1
            base = (args[2], axis)
            if base in known:
                rhs = (known[base][axis] + args[axis]) % MOD
            else:
                c[base] = (c.get(base, 0) - 1) % MOD
                rhs = args[axis] % MOD
        else:  # between: 2*name - a - b == 0
            c[(name, axis)] = 2
            for o in args:
                ov = (o, axis)
                if ov in known:
                    rhs = (rhs + known[ov][axis]) % MOD
                else:
                    c[ov] = (c.get(ov, 0) - 1) % MOD
        if c:
            yield c, rhs


def solve_location(rules, target):
    """Exactly solve `target` even if it sits in a dependency cycle."""
    known = resolve(rules)
    if target in known:
        return known[target]
    coords = []
    for axis in (0, 1):
        piv = {}  # pivot column -> (normalised row, rhs)
        for c, rhs in _equations(rules, known, axis):
            c = {k: v for k, v in c.items() if v % MOD}
            r = rhs
            while c:
                col = min(c)
                if col in piv:
                    pc, pr = piv[col]
                    inv = pow(pc[col], MOD - 2, MOD)
                    f = c[col] * inv % MOD
                    for k, v in pc.items():
                        nv = (c.get(k, 0) - f * v) % MOD
                        if nv:
                            c[k] = nv
                        elif k in c:
                            del c[k]
                    r = (r - f * pr) % MOD
                else:
                    inv = pow(c[col], MOD - 2, MOD)
                    c = {k: v * inv % MOD for k, v in c.items()}
                    r = r * inv % MOD
                    piv[col] = (c, r)
                    break
            else:
                if r % MOD:
                    raise ValueError("inconsistent location instructions")
        col = (target, axis)
        if col not in piv:
            raise ValueError(f"{target} is not uniquely determined")
        coords.append(piv[col][1])
    return tuple(coords)


def test():
    example = """\
A is at 10606,13707
B is +17,-161 from A
C is -91,+60 from D
E is at 10379,13888
G is +0,-0 from H
SHOVEL is between F and C
F is at 9960,13817
D is between E and B
"""
    assert resolve(parse(example))["SHOVEL"] == (10185, 13797)
    # cyclic example: X is never defined directly but pinned by duplicates
    cyclic = """\
P is at 10,20
FKN is between FSWWJM and X
FKN is between TJ and FSWWJM
TJ is +0,+0 from P
"""
    assert solve_location(parse(cyclic), "X") == (10, 20)
    print("tests ok")


if __name__ == "__main__":
    test()
    with open("input") as f:
        actual_input = f.read()
    rules = parse(actual_input)
    print("part 1: SHOVEL is at %d,%d" % resolve(rules)["SHOVEL"])
    x = solve_location(rules, "X")
    print("part 2: X is at %d,%d" % x)
