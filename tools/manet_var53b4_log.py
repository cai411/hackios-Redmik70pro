"""Check disabled CB2 fields, distinguish pre-existing values from writes."""
from pathlib import Path
import re
import sys
from manet_var53b3_log import check as prior_check, STEPS

BEGIN="manet-gpu: b4 begin disabled=1 blocked=1 mask=0x32b"
END=r"manet-gpu: b4 end changed=([0-3]) accepted=3 reverted=\1 exact=1 ok=1 translation=0"

def check(text):
    prior,rows=prior_check(text)
    events=list(dict.fromkeys(re.findall(r"manet-gpu: b4 [^\r\n]+",text)))
    result=re.fullmatch(END,events[-1]) if len(events)==2 and events[0]==BEGIN else None
    positions=[text.find(k) for k in (STEPS[2],*events,STEPS[3])]
    ok=prior and result is not None and min(positions)>=0 and positions==sorted(positions)
    if ok:
        bits=int(result[1])
        for i,name in enumerate(("MAIR0","ACTLR")):
            rows.append(name+(" changed and restored" if bits&(1<<i) else " already matched, write untested"))
    return ok,rows+events+[f"Disabled CB2 field comparison and final state verified={ok} (no translation)"]

if __name__=="__main__":
    success,rows=check(Path(sys.argv[1]).read_text("utf8",errors="replace"))
    print("\n".join(rows))
    sys.exit(0 if success else 1)
