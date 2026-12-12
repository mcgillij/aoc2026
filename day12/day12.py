"""Advent of Code, Day 12.

The workshop is a recursive grid of rooms.  Every mundane room is a forest of
floor cells whose four doors lie at the middle of its four walls.  A key
consequence is that only the central door on each side of a large block can
lead anywhere: every other door on a block boundary is a dead end, both for a
single room and, inductively, for every recursively expanded block.

So a block can be summarised as a four-port gadget: for each pair of its four
central doors, store the shortest path between them (or infinity when they are
disconnected).  A block one level up is a 19x19 grid of gadgets; build the
corresponding port graph, connect neighbouring central doors with unit edges,
and run Dijkstra from each of the four central ports of the whole block.

The initial recursive deployment of T is level 1.  Eight recursive expansions
after that are level 9, so we combine nine times in total.
"""

import heapq
import re
from collections import deque

INF = 10**30
SIDES = "LRUD"


def parse_rooms(text):
    """Return {name: (template_rows, maze_rows)}."""
    rooms = {}
    lines = text.splitlines()

    def is_room(line):
        return re.match(r'Room "(.)":', line.strip()) is not None

    i = 0
    while i < len(lines):
        match = re.match(r'Room "(.)":', lines[i].strip())
        if not match:
            i += 1
            continue
        name = match.group(1)
        i += 1
        while i < len(lines) and not lines[i].strip():
            i += 1
        template = []
        while i < len(lines) and lines[i].strip() and not is_room(lines[i]):
            template.append(lines[i].strip())
            i += 1
        while i < len(lines) and not lines[i].strip():
            i += 1
        maze = []
        while i < len(lines) and lines[i].strip() and not is_room(lines[i]):
            maze.append(lines[i].strip())
            i += 1
        rooms[name] = (template, maze)
    return rooms


def base_gadget(maze):
    """Shortest distances between the four doors of one mundane room."""
    size = len(maze)
    mid = size // 2
    doors = {
        "L": (mid, 0),
        "R": (mid, size - 1),
        "U": (0, mid),
        "D": (size - 1, mid),
    }
    gadget = {}
    for start_side in SIDES:
        start = doors[start_side]
        dist = {start: 0}
        queue = deque([start])
        while queue:
            r, c = queue.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < size and 0 <= nc < size:
                    if maze[nr][nc] == "." and (nr, nc) not in dist:
                        dist[(nr, nc)] = dist[(r, c)] + 1
                        queue.append((nr, nc))
        for end_side in SIDES:
            gadget[(start_side, end_side)] = dist.get(doors[end_side], INF)
        gadget[(start_side, start_side)] = 0
    return gadget


def combine(template, previous):
    """Build the four-port gadget for one template of smaller gadgets."""
    size = len(template)
    mid = size // 2

    def node(row, col, side):
        return (row * size + col) * 4 + side

    node_count = size * size * 4
    graph = [[] for _ in range(node_count)]

    def add_edge(u, v, weight):
        if weight < INF:
            graph[u].append((v, weight))
            graph[v].append((u, weight))

    for row in range(size):
        for col in range(size):
            gadget = previous[template[row][col]]
            for a in range(4):
                for b in range(a + 1, 4):
                    add_edge(
                        node(row, col, a),
                        node(row, col, b),
                        gadget[(SIDES[a], SIDES[b])],
                    )
            if col + 1 < size:
                add_edge(node(row, col, 1), node(row, col + 1, 0), 1)  # R-L
            if row + 1 < size:
                add_edge(node(row, col, 3), node(row + 1, col, 2), 1)  # D-U

    ports = {
        "L": node(mid, 0, 0),
        "R": node(mid, size - 1, 1),
        "U": node(0, mid, 2),
        "D": node(size - 1, mid, 3),
    }

    result = {}
    for start_side in SIDES:
        source = ports[start_side]
        dist = [INF] * node_count
        dist[source] = 0
        heap = [(0, source)]
        while heap:
            d, u = heapq.heappop(heap)
            if d != dist[u]:
                continue
            for v, weight in graph[u]:
                nd = d + weight
                if nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(heap, (nd, v))
        for end_side in SIDES:
            result[(start_side, end_side)] = dist[ports[end_side]]
        result[(start_side, start_side)] = 0
    return result


def solve(text, expansions):
    rooms = parse_rooms(text)
    gadgets = {
        name: base_gadget(maze)
        for name, (template, maze) in rooms.items()
    }
    # Level 1 is the initial recursive deployment of T with no expansions.
    for _ in range(expansions + 1):
        gadgets = {
            name: combine(rooms[name][0], gadgets)
            for name in rooms
        }
    return gadgets["T"][("L", "R")]


EXAMPLE = """Room "T":

92tt9
2929t
TTt2T
ttt29
99t9t

##.##
##..#
..#..
#...#
##.##


Room "t":

t9tt9
9t2tt
t9t9t
tt22t
9tt29

##.##
##..#
..#..
#..##
##.##


Room "9":

92229
ttt9t
t2ttt
t9t29
9tt9t

##.##
###.#
..#..
#.###
##.##


Room "2":

92299
222t2
222t2
9t222
29229

##.##
#..##
..#..
##..#
##.##
"""


def test():
    assert solve(EXAMPLE, 0) == 40
    assert solve(EXAMPLE, 8) == 19472200


if __name__ == "__main__":
    test()
    with open("input") as f:
        actual_input = f.read()
    print(solve(actual_input, 8))
