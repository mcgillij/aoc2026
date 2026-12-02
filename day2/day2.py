from collections import Counter

ORDER = "roygbv"


def solve(program: str) -> int:
    pos = 0  # robot starts at the red waypoint at index 0
    total = 0
    for ch in program:
        target = ORDER.index(ch)
        step = (target - pos) % 6
        if step == 0:
            step = 6  # must travel to the NEXT waypoint of that color
        total += step
        pos += step
    return total


def day2(input: str) -> int:
    total = solve(input.strip())
    print(total)
    return total


def day2_part2(input: str) -> int:
    """Rearrange the program greedily: each instruction is the remaining
    color that would move the robot the furthest."""
    counts = Counter(input.strip())
    pos = 0
    total = 0
    for _ in range(sum(counts.values())):
        best_color, best_step = None, -1
        for i, color in enumerate(ORDER):
            if counts[color] == 0:
                continue
            step = (i - pos) % 6
            if step == 0:
                step = 6
            if step > best_step:
                best_color, best_step = color, step
        counts[best_color] -= 1
        total += best_step
        pos += best_step
    print(total)
    return total


tests = {
    "obbvb": 16,
    "roygbv": 11,
    "vbgyor": 30,
    "vvvvvv": 35,
}
for prog, expected in tests.items():
    assert solve(prog) == expected, f"{prog}: got {solve(prog)}, expected {expected}"

day2("obbvb")  # 16

part2_tests = {
    "rybryb": 32,
    "vrvbvg": 33,
    "groovyyoyo": 55,
    "roygbvroygbvroygbv": 103,
}
for prog, expected in part2_tests.items():
    got = day2_part2(prog)
    assert got == expected, f"{prog}: got {got}, expected {expected}"

actual_input = ""
with open("input") as f:
    actual_input = f.read()

day2(actual_input)
day2_part2(actual_input)
