import re, sys

path = sys.argv[1]
needle = sys.argv[2] if len(sys.argv) > 2 else None
with open(path, "rb") as f:
    lines = f.read().decode("latin-1").split("\n")
if needle:
    pat = re.compile(needle)
    for i, line in enumerate(lines):
        if pat.search(line):
            print(i, line.rstrip()[:220])
else:
    a = int(sys.argv[3]); b = int(sys.argv[4])
    for i in range(a, min(b, len(lines))):
        print(i, lines[i].rstrip()[:220])
