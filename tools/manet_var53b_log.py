"""Strict var53b1 preflight evidence. Repeated loader output is normal."""
import re
import sys
from pathlib import Path
from manet_gpu_log import report

def check(text):
    prior = list(report(text))
    lines = list(dict.fromkeys(re.findall(r"manet-gpu: b[12] [^\r\n]+", text)))
    tag = "b2" if "manet-gpu: b2 " in text else "b1"
    patterns = [
        r"begin published=0",
        r"routes=24 leaves=138 roots_nonzero=[01] lease=0",
        r"hfi_page=16384 queues=17 cmd_msg=1 restored=1",
        r"reading HFI and counter seed",
        r"fw=(?:0|0x[0-9a-f]+) ctrl=0 status=(?:0|0x[0-9a-f]+) seed_valid=1",
        r"SCM availability only",
        r"SCM status=0 available=1 init=0",
        r"end ok=1 reads=102 denied=0 fault=0 published=0 released_cm3=0",
    ]
    if tag=="b2":
        patterns[1:1]=["scan pass=0 reads=51","streams pass=0","snapshot complete"]
        patterns[-1:-1]=["scan pass=1 reads=102","streams pass=1"]
    events_ok = len(lines)==len(patterns) and all(
        re.fullmatch("manet-gpu: "+tag+" "+pattern,line)
        for pattern,line in zip(patterns,lines))
    markers = ["manet-gpu: clock active ",*lines,"manet-gpu: clock end ",
               "manet-gpu: pool end released=17 retained=0 hold=0"]
    pos = [text.find(s) for s in markers]
    ok = (events_ok and min(pos)>=0 and pos==sorted(pos)
          and "Private pool stable across read-only probe and released=True" in prior
          and "Low-gear clock switch (PLL1 520 / HUB 200 / GMU 260) and full restore=True" in prior
          and "Cache maintenance and read-only fault polling verified=True" in prior)
    return ok, prior+lines+[f"Platform preflight verified={ok} (no GMU boot or HFI exchange)"]

if __name__=="__main__":
    success, rows=check(Path(sys.argv[1]).read_text("utf8",errors="replace"))
    print("\n".join(rows))
    sys.exit(0 if success else 1)
