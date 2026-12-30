import os
root = r"D:\ios\work\image-tree-prune-lcl-candidate"
needle = b"failure in %{public}@ of <%{public}@:%p>"
hits = []
for dirpath, dirnames, filenames in os.walk(root):
    for n in filenames:
        p = os.path.join(dirpath, n)
        try:
            if os.path.getsize(p) < 1000: continue
            with open(p, 'rb') as f:
                data = f.read()
        except Exception:
            continue
        if needle in data:
            hits.append(p)
print(len(hits))
for h in hits: print(h)
