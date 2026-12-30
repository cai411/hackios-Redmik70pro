import re, sys

path = sys.argv[1]
pat = re.compile(r'^(t1:|stage0:|=== init|exec |panic|ignite|dyld\[|hakios: crash|load_init|BSD root|apfs: volume)')
with open(path, "rb") as f:
    text = f.read().decode("latin-1")
for i, line in enumerate(text.split("\n")):
    if pat.search(line):
        print(i, line.rstrip()[:220])
