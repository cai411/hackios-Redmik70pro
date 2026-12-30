"""Only accept a complete reversible two-register probe with stable TCR views."""
from pathlib import Path
import re
import sys
from manet_var53b4_log import check as previous, STEPS

def expected(tcr2,tcr):
    suffix=f"tcr2={tcr2} tcr={tcr}"
    rows=["b5b begin "+suffix]
    for n,(field,old,new) in enumerate(((0,"0","0x1"),(1,"0","0x1f300"),
                                        (1,"0x1f300","0"),(0,"0x1","0"))):
        rows.append(f"b5b intent={n} field={field} old={old} target={new}")
        if n==0:
            rows.append("b5a global=0 cb=0x400 mode=0x1 sticky=0")
        if n==3:
            rows.append("b5a global=0 cb=0 mode=0 sticky=0")
        rows.append(f"b5b read={n} got={new} delta={1<<field:#x} "+suffix)
    return ["manet-gpu: "+s for s in rows+["b5b end exact=1 translation=0"]]

def check(text):
    prior,rows=previous(text)
    events=re.findall(r"manet-gpu: b5[ab]? [^\r\n]+",text)
    word=r"(0|0x[0-9a-f]{1,8})"
    match=re.fullmatch(f"manet-gpu: b5b begin tcr2={word} tcr={word}",events[0]) if events else None
    good=False
    if match:
        group=expected(*match.groups())
        pos=[text.find(k) for k in ("manet-gpu: b4 end ",*group,STEPS[3])]
        good=(prior and min(pos)>=0 and pos==sorted(pos) and
              events==group*(len(events)//len(group)))
    return good,rows+events[:12]+[f"CBA2R/CBAR round trip verified={good}, TCR2/TCR read only"]

if __name__=="__main__":
    ok,rows=check(Path(sys.argv[1]).read_text("utf8",errors="replace"))
    print("\n".join(rows))
    sys.exit(0 if ok else 1)
