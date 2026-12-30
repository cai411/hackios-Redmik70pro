import sys

path, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
with open(path, "rb") as f:
    lines = f.read().decode("latin-1").split("\n")
for i in range(a, min(b, len(lines))):
    print(i, lines[i].rstrip()[:220])
