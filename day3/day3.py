def count_squares(grid):
    rows = len(grid)
    cols = len(grid[0])
    total = 0
    for d in range(1, cols):
        for c in range(cols - d):
            tree_rows = [r for r in range(rows) if grid[r][c] == '#' and grid[r][c + d] == '#']
            seen = set(tree_rows)
            for r in tree_rows:
                if r + d in seen:
                    total += 1
    return total


def count_squares_any_rotation(grid):
    trees = [(r, c) for r, line in enumerate(grid) for c, ch in enumerate(line) if ch == '#']
    tree_set = set(trees)
    n = len(trees)
    edge_count = 0
    for i in range(n):
        r1, c1 = trees[i]
        for j in range(i + 1, n):
            r2, c2 = trees[j]
            dr = r2 - r1
            dc = c2 - c1
            # rotate the edge 90 degrees: (dr, dc) -> (dc, -dr)
            if (r1 + dc, c1 - dr) in tree_set and (r2 + dc, c2 - dr) in tree_set:
                edge_count += 1
            # and the other side: (dr, dc) -> (-dc, dr)
            if (r1 - dc, c1 + dr) in tree_set and (r2 - dc, c2 + dr) in tree_set:
                edge_count += 1
    return edge_count // 4


def test():
    one = [
        "#...#",
        ".....",
        ".....",
        ".....",
        "#...#",
    ]
    assert count_squares(one) == 1
    assert count_squares_any_rotation(one) == 1

    assert count_squares_any_rotation([
        ".#...",
        "....#",
        ".....",
        "#....",
        "...#.",
    ]) == 1

    assert count_squares_any_rotation([
        "..#..",
        ".....",
        "#...#",
        ".....",
        "..#..",
    ]) == 1

    assert count_squares_any_rotation([
        "....#..",
        ".......",
        "#......",
        ".......",
        "......#",
        ".......",
        "..#....",
    ]) == 1

    six = [
        "#..#..#",
        ".......",
        ".......",
        "#..#..#",
        ".......",
        ".......",
        "#..#..#",
    ]
    assert count_squares(six) == 5
    assert count_squares_any_rotation(six) == 6

    assert count_squares_any_rotation([
        "..#....",
        "....#..",
        ".#....#",
        "...#...",
        "#....#.",
        "..#....",
        "....#..",
    ]) == 6

    five = [
        "#.###",
        ".##.#",
        "##.##",
        ".#.#.",
        ".##.#",
    ]
    assert count_squares(five) == 1
    assert count_squares_any_rotation(five) == 5

    assert count_squares_any_rotation(["#######"] * 7) == 196
    print("all examples pass")


if __name__ == "__main__":
    test()
    with open("input") as f:
        actual_input = f.read()
    grid = [line for line in actual_input.splitlines() if line]
    print("part 1:", count_squares(grid))
    print("part 2:", count_squares_any_rotation(grid))
