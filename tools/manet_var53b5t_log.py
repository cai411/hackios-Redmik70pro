"""Partial-boot protective hold is distinct from RSC sleep and teardown."""
import re
import sys
from pathlib import Path
from manet_var53b5q_log import features
from manet_var53b5i_log import check as tables
from manet_var53b5p_log import diagnose as p_diag
from manet_var53b5r_log import diagnose as r_diag
from manet_var53b5s_log import diagnose as s_diag

MARK=r"manet-gpu: b5t partial=1 first_boot_done=0 skipped_rsc_sleep=1 reason=first_boot_incomplete attempted=([01]) core_ok=([01]) guard=([01]) reset=1 hold=1"
def assess(text,verified_features):
    def unique(pattern):
        a=list(dict.fromkeys(re.findall(pattern,text)))
        return a[0] if len(a)==1 else None
    mark=unique(r"manet-gpu: b5t [^\r\n]+")
    m=re.fullmatch(MARK,mark or "")
    if not m:return False,False,"Missing/conflicting partial-boot hold marker"
    attempted,core,guard=map(int,m.groups())
    if core and not attempted:return False,False,"Inconsistent checkpoint"
    positive=all(verified_features)
    if bool(core)!=positive:return False,False,"CORE/feature evidence inconsistent"
    # No stage2, sleep attempt, restore, drain or mapping-removal evidence.
    forbidden=(r"manet-gpu: b5[prs] stage=2\b",
               r"manet-gpu: b5o ",
               r"manet-gpu: b5j sleep=1\b",
               r"manet-gpu: b5n sleep=1\b",
               r"manet-gpu: b5j power_restore=",
               r"manet-gpu: b5i (?:baseline=|arbiter=|fresh=)")
    if any(re.search(x,text) for x in forbidden):
        return False,False,"Unexpected teardown-path evidence"
    reset=unique(r"manet-gpu: b5f reset=[^\r\n]+")
    end=unique(r"manet-gpu: b5f end [^\r\n]+")
    state=unique(r"manet-gpu: b5f state [^\r\n]+")
    terminal=unique(r"manet-gpu: b5f terminal return; retain clocks, queue alias and pool until reboot")
    if not all((reset,end,state,terminal)):
        return False,False,"Missing/conflicting reset or final hold state"
    if not re.fullmatch(r"manet-gpu: b5f reset=1 hfi=[01] ack=[01] value=\w+ status=\w+",reset):
        return False,False,"CM3 reset not verified"
    if not re.fullmatch(r"manet-gpu: b5f end phase=\d+ fw=[01] hfi=[01] ack=[01] reset=1 drain=0 removed=0 hold=1",end):
        return False,False,"Resources not proven retained"
    if not re.fullmatch(r"manet-gpu: b5f state ctrl=0x27 global=0 cb=0x400 irq=0 route=0x2 halt=0 ack=0x3 cm3=0x1",state):
        return False,False,"Final context/GX-bus hold state not verified"
    p,_=p_diag(text)
    rr,_=r_diag(text)
    ss,_=s_diag(text)
    p1=unique(r"manet-gpu: b5p stage=1 expected_reset=1 observed=1 valid=1 [^\r\n]+")
    if not guard or p1 is None or "RPMh=" not in p.get(1,""):
        return False,False,"Hold declared; protective stage-1 observation unavailable"
    try:
        pairs=[x.split("=",1) for x in p1.split()[2:]]
        f=dict(pairs)
        assert len(f)==len(pairs) and int(f["req"],0)==0 and int(f["rscbusy"],0)==0
        assert not int(f["rsc"],0)&(1<<16) and int(f["gfx"],0)&1
    except (ValueError,KeyError,AssertionError):
        return False,False,"Stage-1 pre-sleep state is not verified idle/off/request-free"
    # A diagnostic read can fail independently of successful protective hold.
    r1=unique(r"manet-gpu: b5r stage=1 expected_reset=1 observed=[01][^\r\n]*")
    s1=unique(r"manet-gpu: b5s stage=1 expected_reset=1 observed=[01][^\r\n]*")
    if r1 is None or s1 is None:
        return False,False,"Stage-1 diagnostic markers missing/conflicting"
    parts=[unique(fr"manet-gpu: b5s stage=1 part={i} raw=[^\r\n]+") for i in range(3)]
    ordered=[reset,p1,r1,s1,*[x for x in parts if x is not None],mark,end,state,terminal]
    if attempted:
        q=unique(r"manet-gpu: b5q ifpc=[^\r\n]+")
        p0=unique(r"manet-gpu: b5p stage=0 [^\r\n]+")
        if not q or not p0:return False,False,"Attempt marker lacks feature checkpoint"
        ordered=[q,p0,*ordered]
    elif re.search(r"manet-gpu: b5q ifpc=",text):
        return False,False,"Feature attempt contradicts skip marker"
    pos=[text.find(x) for x in ordered]
    if min(pos)<0 or not all(a<b for a,b in zip(pos,pos[1:])):
        return False,False,"Protective hold record order invalid"
    return True,positive,"Safe partial hold verified; RSC sleep and teardown deliberately unverified"
if __name__=="__main__":
    text=Path(sys.argv[1]).read_text("utf8",errors="replace")
    perf,bw,drain,_=tables(text)
    f=features(text,perf and bw)
    safe,positive,reason=assess(text,f)
    print(reason)
    rs,_=r_diag(text); ss,_=s_diag(text)
    diag=bool(rs.get(1) is not None and rs[1][0]==0x3ff and ss.get(1) is not None and ss[1][0]==0x1ffff)
    print(f"stage1_diagnostic_complete={diag}")
    print(f"feature_acks={f} core_path_verified={positive} partial_hold_verified={safe} teardown_verified=False")
    sys.exit(0 if safe else 1)
