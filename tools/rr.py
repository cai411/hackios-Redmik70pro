import sys

path = r"C:\Users\Administrator\Documents\deepseek-harness\default-workspace\manet-bringup\dist\xnu-t1.log"
start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
end = int(sys.argv[2]) if len(sys.argv) > 2 else 120
with open(path, "rb") as f:
    text = f.read().decode("latin-1")
lines = text.split("\n")
for i in range(start, min(end, len(lines))):
    print(i, lines[i].rstrip()[:200])
