"""Advent of Code, Day 10.

Part 1: each instruction moves one robot.  The cost is the minimum-cost
assignment of robots to shelters, using BFS distances.

Part 2: an instruction moves every robot in the region.  Because the regions
consist of disconnected components (one robot and one shelter each), this is a
shortest-word problem in the product of the robots' small automata.  A* with an
admissible pairwise-distance heuristic solves it quickly.
"""

import heapq
from collections import deque

import numpy as np
from scipy.optimize import linear_sum_assignment

WALKABLE = set(".#@S") - {"#"}
DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))  # up, down, left, right


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


def parse_regions(text):
    regions = []
    for block in text.strip().split("\n\n"):
        lines = [line.rstrip("\n") for line in block.splitlines() if line.strip()]
        if lines:
            regions.append(lines)
    return regions


def find_tiles(grid, symbol):
    return [
        (r, c)
        for r, row in enumerate(grid)
        for c, ch in enumerate(row)
        if ch == symbol
    ]


# ---------------------------------------------------------------------------
# Part 1
# ---------------------------------------------------------------------------


def shortest_distances(grid, start):
    """BFS distances from start over walkable tiles; -1 where unreachable."""
    height, width = len(grid), len(grid[0])
    dist = [[-1] * width for _ in range(height)]
    sr, sc = start
    dist[sr][sc] = 0
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        for dr, dc in DIRECTIONS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < height and 0 <= nc < width:
                if grid[nr][nc] in WALKABLE and dist[nr][nc] == -1:
                    dist[nr][nc] = dist[r][c] + 1
                    queue.append((nr, nc))
    return dist


def region_min_instructions(grid):
    robots = find_tiles(grid, "@")
    shelters = find_tiles(grid, "S")

    if len(robots) != len(shelters):
        raise ValueError(
            f"region has {len(robots)} robots but {len(shelters)} shelters"
        )

    infinity = 10**9
    cost = np.full((len(robots), len(shelters)), infinity, dtype=np.int64)
    for i, robot in enumerate(robots):
        dist = shortest_distances(grid, robot)
        for j, (sr, sc) in enumerate(shelters):
            d = dist[sr][sc]
            if d >= 0:
                cost[i, j] = d

    rows, cols = linear_sum_assignment(cost)
    total = int(cost[rows, cols].sum())
    if total >= infinity:
        raise ValueError("no feasible assignment for region")
    return total


def solve_part1(text):
    values = [region_min_instructions(grid) for grid in parse_regions(text)]
    product = 1
    for value in values:
        product *= value
    return values, product


# ---------------------------------------------------------------------------
# Part 2
# ---------------------------------------------------------------------------


def build_component_automaton(grid, start, shelter):
    """Return (start_index, shelter_index, transition_table).

    States are the tiles reachable from start.  An instruction moves to the
    neighbouring tile, or leaves the robot in place if that move is blocked.
    """
    height, width = len(grid), len(grid[0])
    seen = {start}
    order = [start]
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        for dr, dc in DIRECTIONS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < height and 0 <= nc < width:
                if grid[nr][nc] in WALKABLE and (nr, nc) not in seen:
                    seen.add((nr, nc))
                    order.append((nr, nc))
                    queue.append((nr, nc))

    index = {pos: i for i, pos in enumerate(order)}
    transitions = []
    for r, c in order:
        row = []
        for dr, dc in DIRECTIONS:
            nxt = (r + dr, c + dc)
            row.append(index[nxt] if nxt in index else index[(r, c)])
        transitions.append(row)

    return index[start], index[shelter], transitions


def reverse_transitions(transitions):
    """rev[d][next_state] = states that move to next_state via direction d."""
    n = len(transitions)
    rev = [[[] for _ in range(n)] for _ in range(4)]
    for state in range(n):
        for d in range(4):
            rev[d][transitions[state][d]].append(state)
    return rev


def pair_distance_table(trans_a, goal_a, trans_b, goal_b):
    """Shortest word lengths taking both automata from every pair to goal."""
    n_a, n_b = len(trans_a), len(trans_b)
    rev_a = reverse_transitions(trans_a)
    rev_b = reverse_transitions(trans_b)

    total = n_a * n_b
    infinity = 1 << 30
    dist = [infinity] * total

    goal = goal_a * n_b + goal_b
    dist[goal] = 0
    queue = deque([goal])

    while queue:
        state = queue.popleft()
        a, b = divmod(state, n_b)
        next_dist = dist[state] + 1
        for d in range(4):
            for prev_a in rev_a[d][a]:
                base = prev_a * n_b
                for prev_b in rev_b[d][b]:
                    prev = base + prev_b
                    if dist[prev] == infinity:
                        dist[prev] = next_dist
                        queue.append(prev)

    return dist


def region_min_broadcast_instructions(grid):
    robots = find_tiles(grid, "@")
    shelters = set(find_tiles(grid, "S"))

    starts = []
    goals = []
    transitions = []

    for robot in robots:
        # The robot's connected component must contain exactly one shelter.
        component = {robot}
        queue = deque([robot])
        shelter = None
        while queue:
            r, c = queue.popleft()
            if (r, c) in shelters:
                shelter = (r, c)
                break
            for dr, dc in DIRECTIONS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < len(grid) and 0 <= nc < len(grid[0]):
                    if grid[nr][nc] in WALKABLE and (nr, nc) not in component:
                        component.add((nr, nc))
                        queue.append((nr, nc))
        if shelter is None:
            raise ValueError("robot cannot reach any shelter")

        start_index, goal_index, table = build_component_automaton(
            grid, robot, shelter
        )
        starts.append(start_index)
        goals.append(goal_index)
        transitions.append(table)

    start = tuple(starts)
    goal = tuple(goals)
    if start == goal:
        return 0
    if len(robots) == 1:
        # No pair heuristic; plain BFS / Dijkstra on one automaton.
        dist = [1 << 30] * len(transitions[0])
        dist[start[0]] = 0
        queue = deque([start[0]])
        while queue:
            state = queue.popleft()
            if state == goal[0]:
                return dist[state]
            for d in range(4):
                nxt = transitions[0][state][d]
                if dist[nxt] == (1 << 30):
                    dist[nxt] = dist[state] + 1
                    queue.append(nxt)
        return dist[goal[0]]

    # Exact distance tables for every pair of robots.  Any word that solves
    # all robots also solves each pair, so the maximum over pairs is an
    # admissible (and consistent) lower bound.
    pair_info = []
    for i in range(len(robots)):
        for j in range(i + 1, len(robots)):
            table = pair_distance_table(
                transitions[i], goals[i], transitions[j], goals[j]
            )
            pair_info.append((i, j, len(transitions[j]), table))

    infinity = 1 << 30

    def heuristic(state):
        best = 0
        for i, j, n_j, table in pair_info:
            d = table[state[i] * n_j + state[j]]
            if d == infinity:
                return infinity
            if d > best:
                best = d
        return best

    def next_state(state, direction):
        return tuple(
            transitions[i][state[i]][direction] for i in range(len(robots))
        )

    # A* search.
    start_h = heuristic(start)
    queue = [(start_h, 0, start)]
    best_cost = {start: 0}

    while queue:
        _, cost, state = heapq.heappop(queue)
        if state == goal:
            return cost
        if cost > best_cost.get(state, infinity):
            continue
        next_cost = cost + 1
        for d in range(4):
            nxt = next_state(state, d)
            if next_cost >= best_cost.get(nxt, infinity):
                continue
            h = heuristic(nxt)
            if h == infinity:
                continue
            best_cost[nxt] = next_cost
            heapq.heappush(queue, (next_cost + h, next_cost, nxt))

    raise ValueError("no broadcast solution for region")


def solve_part2(text):
    values = [region_min_broadcast_instructions(grid) for grid in parse_regions(text)]
    product = 1
    for value in values:
        product *= value
    return values, product


# ---------------------------------------------------------------------------
# Tests and entry point
# ---------------------------------------------------------------------------

EXAMPLE = """\
###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

#########################
#@..#.#@....#@..#.#@....#
#.###.#.#####.#.#.#####.#
#.....#.#...#.#.#.#.#...#
#####.#.#.###.###.#.#.###
#....S#....S#....S#....S#
#########################

#########################
#@..#...#@....#.#@......#
#.#.#.#.#.#####.#.#.#####
#.#...#.#.#.....#.#.....#
#.#######.#.###.#.#####.#
#...#...#.#...#.#.#...#.#
#.#.#.###.###.#.#.###.#.#
#.#....S#.....#S#...#..S#
#########################
"""


def test():
    assert solve_part1(EXAMPLE) == ([28, 36, 48], 48384)
    assert solve_part2(EXAMPLE) == ([21, 16, 34], 11424)


if __name__ == "__main__":
    test()
    with open("input") as f:
        actual_input = f.read()

    values1, product1 = solve_part1(actual_input)
    print("Part 1 per-region minima:", values1)
    print("Part 1 product:", product1)

    values2, product2 = solve_part2(actual_input)
    print("Part 2 per-region minima:", values2)
    print("Part 2 product:", product2)
