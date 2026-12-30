import re, sys

path = r"C:\Users\Administrator\Documents\deepseek-harness\default-workspace\manet-bringup\dist\xnu-t1.log"
pat = re.compile(r'^(t1:|=== init|panic|exec |load_init|stage0:|BSD root|apfs: volume|ignite|dyld|hakios:)')
with open(path, "rb") as f:
    text = f.read().decode("latin-1")
for i, line in enumerate(text.split("\n")):
    if pat.search(line):
        print(i, line.rstrip()[:220])
