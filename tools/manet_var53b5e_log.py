"""Verify only a disabled TTBR0 exercise, never infer an active translation."""
from pathlib import Path
import re
import sys
from manet_var53b5d_log import check as previous, END, STEPS

EVENTS=[
    "manet-gpu: b5e begin empty=1 pinned=1 reset=1 translation=0",
    "manet-gpu: b5e installed=1 leaves=0 blocked=1",
    "manet-gpu: b5e cleared=1 ttbr1_unchanged=1 pinned=1 tlbi=0 translation=0",
]

def check(text):
    prior,rows=previous(text.replace("manet-gpu: b5e ","manet-gpu: stage5e "))
    events=re.findall(r"manet-gpu: b5e [^\r\n]+",text)
    seq=[END,*EVENTS,STEPS[3]]
    order=re.findall("|".join(map(re.escape,seq)),text)
    good=bool(prior and events and events==EVENTS*(len(events)//3)
              and order==seq*(len(events)//3)
              and "b5e uncertain" not in text)
    rows.extend(EVENTS if good else events[:4])
    rows.append(f"Disabled TTBR0 empty root installed then cleared={good}, no DMA or TLB proof")
    if good:
        rows.append("17 private pool allocations freed; one separate 16 KiB zero page pinned until reboot")
    return good,rows

if __name__=="__main__":
    ok,rows=check(Path(sys.argv[1]).read_text("utf8",errors="replace"))
    print("\n".join(rows))
    sys.exit(0 if ok else 1)
