import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import coo_matrix, vstack

SHAPES = {
    "|": {"U", "D"},
    "-": {"L", "R"},
    "F": {"D", "R"},
    "7": {"D", "L"},
    "L": {"U", "R"},
    "J": {"U", "L"},
}
BASE_TIME = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}
ALL_SHAPES = {frozenset(v) for v in SHAPES.values()}
CANON = {frozenset(v): k for k, v in SHAPES.items()}
DIRS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
OPP = {"U": "D", "D": "U", "L": "R", "R": "L"}


# ---------------------------------------------------------------------------
# Part 1: deduce every trace shape that is forced by local consistency.
# ---------------------------------------------------------------------------

def deduce(grid):
    """Return a grid where each cell holds '#', a forced trace, or '.'."""
    h, w = len(grid), len(grid[0])

    # domain[(r, c)] is the set of possible connection sets (frozensets of dirs).
    domain = {}
    for r in range(h):
        for c in range(w):
            ch = grid[r][c]
            if ch == ".":
                domain[(r, c)] = set(ALL_SHAPES)
            elif ch == "#":
                domain[(r, c)] = set()  # obstruction: never connects
            else:
                domain[(r, c)] = {frozenset(SHAPES[ch])}

    def possible_connections(cell, direction):
        ds = domain[cell]
        if not ds:  # obstruction or board edge
            return {False}
        return {direction in shape for shape in ds}

    changed = True
    while changed:
        changed = False
        for (r, c), ds in list(domain.items()):
            if len(ds) <= 1:
                continue
            new_ds = set()
            for shape in ds:
                ok = True
                for d, (dr, dc) in DIRS.items():
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < h and 0 <= nc < w:
                        theirs = possible_connections((nr, nc), OPP[d])
                    else:
                        theirs = {False}
                    if (d in shape) not in theirs:
                        ok = False
                        break
                if ok:
                    new_ds.add(shape)
            if new_ds != ds:
                domain[(r, c)] = new_ds
                changed = True

    result = []
    for r in range(h):
        row = []
        for c in range(w):
            if grid[r][c] == "#":
                row.append("#")
            elif len(domain[(r, c)]) == 1:
                row.append(CANON[next(iter(domain[(r, c)]))])
            else:
                row.append(".")
        result.append("".join(row))
    return result


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def print_time(grid):
    total = 0
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch in BASE_TIME:
                total += BASE_TIME[ch] * (1 + r + 1000 * c)
    return total


# ---------------------------------------------------------------------------
# Part 2: complete the board into one closed loop.
# ---------------------------------------------------------------------------

def complete_loop(grid, time_limit=600):
    """Fill every '.' so that all traces form a single closed loop.

    This is a 2-factor problem: every non-obstruction cell must have exactly
    two incident trace edges, and the result must be connected (one cycle).
    It is solved as a MIP, adding subtour-elimination cuts until connected.
    """
    h, w = len(grid), len(grid[0])
    cells = [(r, c) for r in range(h) for c in range(w) if grid[r][c] != "#"]
    cid = {p: i for i, p in enumerate(cells)}
    n = len(cells)

    edges = []
    eid = {}

    def edge_id(a, b):
        key = (a, b) if a < b else (b, a)
        if key not in eid:
            eid[key] = len(edges)
            edges.append(key)
        return eid[key]

    for r, c in cells:
        for d, (dr, dc) in (("D", (1, 0)), ("R", (0, 1))):
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != "#":
                edge_id((r, c), (nr, nc))
    E = len(edges)

    # Bounds from the already-known traces.
    lb = np.zeros(E)
    ub = np.ones(E)
    for r, c in cells:
        ch = grid[r][c]
        if ch not in SHAPES:
            continue
        for d, (dr, dc) in DIRS.items():
            nr, nc = r + dr, c + dc
            connected = d in SHAPES[ch]
            if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != "#":
                e = eid[tuple(sorted(((r, c), (nr, nc))))]
                if connected:
                    lb[e] = 1
                else:
                    ub[e] = 0
            elif connected:
                raise ValueError("known trace points off the board")

    # Degree constraint: every non-obstruction cell has degree exactly two.
    rows, cols, vals = [], [], []
    for r, c in cells:
        i = cid[(r, c)]
        for d, (dr, dc) in DIRS.items():
            nr, nc = r + dr, c + dc
            if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != "#":
                e = eid[tuple(sorted(((r, c), (nr, nc))))]
                rows.append(i)
                cols.append(e)
                vals.append(1.0)
    Adeg = coo_matrix((vals, (rows, cols)), shape=(n, E)).tocsr()

    # Subtour-elimination cuts: at least two edges must cross every cut that
    # separates a current cycle from the rest of the board.
    cut_mats = []
    cut_lb = []
    for _ in range(200):
        A = vstack([Adeg] + cut_mats, format="csr")
        lo = np.concatenate([np.full(n, 2.0), np.array(cut_lb, dtype=float)])
        hi = np.concatenate([np.full(n, 2.0), np.full(len(cut_lb), np.inf)])
        res = milp(
            c=np.zeros(E),
            integrality=np.ones(E),
            bounds=Bounds(lb, ub),
            constraints=LinearConstraint(A, lo, hi),
            options={"time_limit": time_limit},
        )
        if not res.success:
            raise RuntimeError(f"MIP failed: {res.message}")

        x = np.rint(res.x).astype(int)
        selected = [e for e in range(E) if x[e] == 1]

        parent = list(range(n))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        for e in selected:
            a, b = edges[e]
            union(cid[a], cid[b])

        comps = {}
        for i in range(n):
            comps.setdefault(find(i), []).append(i)

        if len(comps) == 1:
            result = []
            for r in range(h):
                row = []
                for c in range(w):
                    if grid[r][c] == "#":
                        row.append("#")
                        continue
                    ds = set()
                    for d, (dr, dc) in DIRS.items():
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < h and 0 <= nc < w and grid[nr][nc] != "#":
                            e = eid[tuple(sorted(((r, c), (nr, nc))))]
                            if x[e] == 1:
                                ds.add(d)
                    row.append(CANON[frozenset(ds)])
                result.append("".join(row))
            return result

        # Add one cut for each current cycle.
        comp_of = [find(i) for i in range(n)]
        for members in comps.values():
            member_set = set(members)
            cut_edges = [
                e
                for e, (a, b) in enumerate(edges)
                if (cid[a] in member_set) != (cid[b] in member_set)
            ]
            cc = np.array(cut_edges)
            rr = np.zeros(len(cc), dtype=int)
            vv = np.ones(len(cc))
            cut_mats.append(coo_matrix((vv, (rr, cc)), shape=(1, E)).tocsr())
            cut_lb.append(2.0)

    raise RuntimeError("subtour elimination did not converge")


# ---------------------------------------------------------------------------
# Tests and entry point
# ---------------------------------------------------------------------------

def test():
    example1 = [
        "...#..",
        "......",
        "F...F.",
        "L..7..",
        "......",
        "...#..",
    ]
    assert print_time(deduce(example1)) == 290521

    example2 = ["F-7", "|#|", "L-J"]
    assert print_time(deduce(example2)) == 50104

    example3 = [
        "..........",
        ".|.F..|...",
        "..|....-..",
        "...L.F-..J",
        "L...#...-.",
        ".....-...|",
        "..7#L..|..",
        "|.........",
        "..||..-.-.",
        "..........",
    ]
    assert print_time(deduce(example3)) == 1853455

    loop1 = [
        "F-7#F7",
        "L.....",
        "F..JF.",
        "L..7..",
        "F.....",
        "L-J#LJ",
    ]
    assert print_time(complete_loop(loop1)) == 662985

    loop2 = [
        "F7F-.....7",
        "|||F..|L..",
        "..||FJL-..",
        "...LJF-..J",
        "L..7#L..-7",
        "F..JF-.F7|",
        "|F7#L..|||",
        "|||F...JLJ",
        "||||..---7",
        "LJLJL----J",
    ]
    assert print_time(complete_loop(loop2)) == 2663193


if __name__ == "__main__":
    test()
    with open("input") as f:
        actual_input = f.read()
    grid = actual_input.split()

    partially_repaired = deduce(grid)
    print("Part 1:", print_time(partially_repaired))

    fully_repaired = complete_loop(partially_repaired)
    print("Part 2:", print_time(fully_repaired))
