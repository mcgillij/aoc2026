from collections import Counter


test_input = """57
57
55
57
76
78
57
45
43
78
43
76
43
78
57
45
57
76
43
43
76"""

def day1(input):
    input_list = [line for line in input.split("\n") if line.strip()]

    counted = Counter(input_list)

    print(counted)

    common = counted.most_common(3)

    value_list = [int(c[0]) for c in common]
    print(value_list)
    summed_total = value_list[0] * value_list[1] * value_list[2]
    print(summed_total)

def day1_part2(input): #least common
    input_list = [line for line in input.split("\n") if line.strip()]

    counted = Counter(input_list)

    print(counted)

    common = counted.most_common()[:-3-1:-1]

    value_list = [int(c[0]) for c in common]
    print(value_list)
    summed_total = value_list[0] * value_list[1] * value_list[2]
    print(summed_total)

day1(test_input)
day1_part2(test_input)

actual_input=""
with open("input") as f:
    actual_input = f.read()

#print(actual_input)

day1(actual_input)
day1_part2(actual_input)
