"""Check a real var53b3 FAULT-only SID5 probe, including prior platform checks."""
from pathlib import Path
import re
import sys
from manet_var53b_log import check as platform_check

STEPS = (
    "manet-gpu: b3 begin reset=1 translation=0",
    "manet-gpu: b3 roots64=1",
    "manet-gpu: b3 handlers=2 global=705 bank=711",
    "manet-gpu: b3 end writes=2 matched=1 restored=1 idle=1 irq=0 fsr=0 ok=1 translation=0",
)

def check(text):
    prior,rows=platform_check(text)
    events=tuple(dict.fromkeys(re.findall(r"manet-gpu: b3 [^\r\n]+",text)))
    markers=("manet-gpu: b2 streams pass=1",*STEPS,"manet-gpu: b2 end ok=1",
             "manet-gpu: pool end released=17 retained=0 hold=0")
    positions=[text.find(item) for item in markers]
    ok=(prior and events==STEPS and min(positions)>=0 and positions==sorted(positions)
        and "--- loader_return_after expired ---" in text
        and "Unhandled implementation specific error" not in text)
    return ok,rows+list(events)+[f"SID5 FAULT match and removal verified={ok} (no translation or DMA)"]

if __name__=="__main__":
    passed,rows=check(Path(sys.argv[1]).read_text("utf8",errors="replace"))
    print("\n".join(rows))
    sys.exit(0 if passed else 1)
