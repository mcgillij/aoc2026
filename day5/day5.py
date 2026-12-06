import re


def parse_buttons(text):
    buttons = []
    for tok in re.findall(r"\[[^\]]*\]", text):
        if tok == "[oct]":
            buttons.append(("oct",))
        elif tok == "[bksp]":
            buttons.append(("bksp",))
        elif tok.startswith("[*"):
            buttons.append(("mul", int(tok[2:-1])))
        elif tok.startswith("[/"):
            buttons.append(("div", int(tok[2:-1])))
        elif "->" in tok:
            a, b = tok[1:-1].split("->")
            buttons.append(("rep", a, b))
        else:
            buttons.append(("app", int(tok[1:-1])))
    return buttons


def press(value, button):
    kind = button[0]
    if kind == "app":
        a = button[1]
        return value * 10 + a if value != 0 else a
    if kind == "mul":
        return value * button[1]
    if kind == "div":
        return value // button[1]
    if kind == "rep":
        a, b = button[1], button[2]
        return int(str(value).replace(a, b) or "0")
    if kind == "oct":
        return int(oct(value)[2:])
    if kind == "bksp":
        return value // 10
    raise ValueError(kind)


def reachable(text, max_presses=3, limit=None):
    buttons = parse_buttons(text)
    seen = {0}
    frontier = {0}
    for _ in range(max_presses):
        frontier = {press(v, b) for v in frontier for b in buttons}
        if limit is not None:
            frontier &= set(range(limit))
        seen |= frontier
    return seen


def reachable_unbounded(text, limit=10000):
    """BFS to closure on a finite screen (values 0..limit-1).

    A button that would push the value past the screen limit does nothing.
    """
    buttons = parse_buttons(text)
    states = range(limit)
    seen = {0}
    frontier = {0}
    while frontier:
        frontier = {
            nv for v in frontier for b in buttons
            if (nv := press(v, b)) < limit and nv not in seen
        }
        seen |= frontier
    return seen


def test():
    example = "[9] [*9] [/2] [1->9] [oct] [bksp]"
    total = sum(reachable(example))
    assert total == 4268, total
    print("test ok:", total)
    total = sum(reachable_unbounded(example))
    assert total == 35332647, total
    print("test ok (unbounded):", total)


if __name__ == "__main__":
    test()
    with open("input") as f:
        actual_input = f.read()
    print("answer:", sum(reachable(actual_input)))
    print("answer (any presses):", sum(reachable_unbounded(actual_input)))
