import sys, bisect
rows=[]
for ln in open(r"dist\images.txt", encoding="utf-16", errors="replace"):
    ln=ln.rstrip("\n")
    if not ln: continue
    parts=ln.split(None,1)
    if len(parts)<2: continue
    try: va=int(parts[0],16)
    except: continue
    rows.append((va, parts[1].strip()))
rows.sort(); vas=[r[0] for r in rows]
slide=int(sys.argv[1],16)
for a in sys.argv[2:]:
    u=int(a,16)
    if u>0x100000000: u-=slide
    k=bisect.bisect_right(vas,u)-1
    if k<0: print(f"{a}: ?"); continue
    va,nm=rows[k]
    print(f"{a} -> {u:#x} {nm} +{u-va:#x}")

