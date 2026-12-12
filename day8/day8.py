"""Advent of Code 2026, Day 8 - Anticryptographic Passwords.

Extend the seed step by step. On step N, take the N letters starting at the
Nth letter (1-based) and append them in reverse, until the string is long
enough to contain the password.

Part 2 moves the password start past 10^14, so the string cannot be built in
memory. Instead, a single character is located by walking backwards through
the steps: if the position was appended on step N, undo the reversal to get
its position in the previous step's string, and repeat.
"""

from math import isqrt


def parse(text):
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        key, _, value = line.partition(":")
        values[key.strip().lower()] = value.strip()
    return (
        values["seed"],
        int(values["password start"]),
        int(values["password length"]),
    )


def char_at(position, seed):
    """Return the 1-based `position` character of the fully extended string."""
    while position > len(seed):
        # Smallest step N with seed length + N(N+1)/2 >= position.
        d = position - len(seed)
        step = (isqrt(8 * d + 1) - 1) // 2
        if step * (step + 1) // 2 < d:
            step += 1
        previous_length = len(seed) + (step - 1) * step // 2
        offset = position - previous_length  # 1-based within the copied chunk
        # The chunk is previous[N-1 : 2N-1] reversed, so its offset-th
        # letter is at 1-based position 2N - offset in the previous string.
        position = 2 * step - offset
    return seed[position - 1]


def generate(seed, start, length):
    """Return the password of `length` letters starting at 1-based `start`."""
    return "".join(char_at(start + i, seed) for i in range(length))


def generate_slow(seed, start, length):
    """Direct simulation, used to check `generate` on small inputs."""
    word = seed
    step = 1
    needed = start - 1 + length
    while len(word) < needed:
        word += word[step - 1:step - 1 + step][::-1]
        step += 1
    return word[start - 1:start - 1 + length]


def test():
    assert generate_slow("abcde", 60, 8) == "dceacbed"
    assert generate("abcde", 60, 8) == "dceacbed"
    assert generate("abcde", 10**14 + 60, 8) == "edebcaac"
    for seed in ("ab", "abcde", "cthspkfg"):
        for start in (1, 2, 5, 20, 60, 200):
            for length in (1, 8, 16):
                assert generate(seed, start, length) == generate_slow(
                    seed, start, length
                )
    print("tests ok")


if __name__ == "__main__":
    test()
    with open("input") as f:
        actual_input = f.read()
    seed, start, length = parse(actual_input)
    print("part 1 password:", generate(seed, start, length))
    print("part 2 password:", generate(seed, start + 100000000000000, length))
