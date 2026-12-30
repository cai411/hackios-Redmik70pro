"""Require a clean, ordered CBA2R transition and reverse transition."""
from pathlib import Path
import re
import sys
from manet_var53b5_log import check as prior

def check(text):
    ok,rows=prior(text)
    events=list(dict.fromkeys(re.findall(r"manet-gpu: b5a [^\r\n]+",text)))
    valid=["manet-gpu: b5a global=0 cb=0 mode=0x1 sticky=0",
           "manet-gpu: b5a global=0 cb=0x400 mode=0x1 sticky=0"]
    last="manet-gpu: b5a global=0 cb=0 mode=0 sticky=0"
    clean=(len(events)>=2 and events[-1]==last and all(s in valid for s in events[:-1]))
    if clean:
        pos=[text.find(x) for x in ("manet-gpu: b5 begin ",events[0],"manet-gpu: b5 step=0 ",
                                    "manet-gpu: b5 step=3 ",last,"manet-gpu: b5 end ")]
        clean=min(pos)>=0 and pos==sorted(pos)
    return ok and clean,rows+events+[f"Separated global and CB2 status transition verified={clean}"]

if __name__=="__main__":
    passed,rows=check(Path(sys.argv[1]).read_text("utf8",errors="replace"))
    print("\n".join(rows))
    sys.exit(0 if passed else 1)
