from collections import deque


def parse(text):
    adj = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        left, right = line.split("-")
        a = int(left)
        for b in map(int, right.split(",")):
            adj.setdefault(a, set()).add(b)
            adj.setdefault(b, set()).add(a)
    return adj


def bfs(adj, start):
    dist = {start: 0}
    queue = deque([start])
    while queue:
        v = queue.popleft()
        for w in adj[v]:
            if w not in dist:
                dist[w] = dist[v] + 1
                queue.append(w)
    return dist


def farthest(dist):
    return max(dist, key=dist.get)


def find_corners(adj):
    """Return the four corner IDs and the BFS distances from corners[0]."""
    a = farthest(bfs(adj, next(iter(adj))))  # some corner
    da = bfs(adj, a)
    b = farthest(da)  # opposite corner (unique farthest from a corner)
    db = bfs(adj, b)
    # The other two corners lie on the a-b anti-diagonal (da[v] == db[v]).
    # Walking out from each of a's two (perpendicular) neighbours, the
    # farthest anti-diagonal node is one of them.
    anti = [v for v in adj if da[v] == db[v]]
    nbrs = [v for v in adj[a] if da[v] == 1]
    assert len(nbrs) == 2, nbrs
    corners = [a, b]
    for n in nbrs:
        dn = bfs(adj, n)
        corners.append(farthest({v: dn[v] for v in anti}))
    return corners, da


def middle(adj):
    corners, _ = find_corners(adj)
    dists = [bfs(adj, c) for c in corners]
    # The middle uniquely minimises the max distance to the four corners.
    scores = {v: max(d[v] for d in dists) for v in adj}
    best = min(scores.values())
    winners = [v for v, s in scores.items() if s == best]
    assert len(winners) == 1, winners
    return winners[0]


def grid_coords(adj):
    """Map every light to (x, y), with corners[0] at (0, 0) and the opposite
    corner at (m, m). Distances from the four corners give exact coordinates."""
    corners, da = find_corners(adj)
    m = da[corners[1]] // 2
    d2 = bfs(adj, corners[2])
    coords = {}
    for v in adj:
        s = da[v]  # x + y
        t = d2[v] - m  # +(x - y) or -(x - y), depending on which axis came first
        coords[v] = ((s + t) // 2, (s - t) // 2)
    # Sanity: the frame must reproduce the wire map exactly.
    assert all(0 <= x <= m and 0 <= y <= m for x, y in coords.values())
    assert {(x, y) for x, y in coords.values()} == {
        (x, y) for x in range(m + 1) for y in range(m + 1)
    }
    for v, ws in adj.items():
        xv, yv = coords[v]
        for w in ws:
            xw, yw = coords[w]
            assert abs(xv - xw) + abs(yv - yw) == 1, (v, w)
    return coords, m


def add(p, q):
    return (p[0] + q[0], p[1] + q[1])


def sub(p, q):
    return (p[0] - q[0], p[1] - q[1])


def orient(coords, anchors):
    """Find the flip/rotate/translate map taking our grid frame onto the
    target coordinates; anchors maps light IDs to their target (x, y)."""
    (i1, t1), *rest = list(anchors.items())
    matches = []
    for swap in (False, True):
        for sx in (1, -1):
            for sy in (1, -1):
                def place(p, swap=swap, sx=sx, sy=sy):
                    x, y = sx * p[0], sy * p[1]
                    return (y, x) if swap else (x, y)
                off = sub(t1, place(coords[i1]))
                if all(add(place(coords[i]), off) == t for i, t in rest):
                    matches.append((place, off))
    assert len(matches) == 1, matches
    return matches[0]


def test():
    example = """
7-8
6-9,8
1-4,6
5-7,6,2
9-2,4
3-1
8-3
"""
    assert middle(parse(example)) == 6
    print("test ok: middle = 6")
    coords, _ = grid_coords(parse(example))
    place, off = orient(coords, {1: (11, 20), 2: (10, 22), 3: (12, 20)})
    assert add(place(coords[7]), off) == (12, 22)
    print("test ok: light 7 at 12,22")


if __name__ == "__main__":
    test()
    with open("input") as f:
        actual_input = f.read()
    adj = parse(actual_input)
    print("answer 1:", middle(adj))
    coords, _ = grid_coords(adj)
    place, off = orient(coords, {1: (47, 30), 2: (29, 59), 3: (56, 35)})
    x, y = add(place(coords[2026]), off)
    print("answer 2:", f"{x},{y}")
