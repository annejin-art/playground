# 1. Load the input into a list
with open("input.txt") as f:
    ids = [int(line) for line in f if line.strip()]

# 2. The target variable is a dict
counts = {}

# 3. Loop the list: new ID starts at 1, existing ID gets +1
for id_ in ids:
    if id_ in counts:
        counts[id_] += 1
    else:
        counts[id_] = 1

# 4. Find the 3 keys with the biggest values
top3 = sorted(counts, key=counts.get, reverse=True)[:3]

# 5. Multiply the top 3 keys and print the result
result = top3[0] * top3[1] * top3[2]
print(top3, result)
