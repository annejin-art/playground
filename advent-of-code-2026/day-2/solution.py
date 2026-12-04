with open("input.txt") as f:
    l = f.read().strip()

waypoints = "roygbv"
p = 0
d = 0

for item in l:
    target = waypoints.index(item)   # where this colour sits, 0-5
    step = (target - p) % 6          # steps forward on the clock
    if step == 0:
        step = 6                     # same colour means a full lap
    d += step
    p = target

print(d)
