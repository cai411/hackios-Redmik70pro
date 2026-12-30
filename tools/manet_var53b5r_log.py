"""TCS-only evidence; do not infer sleep success from completed voting."""
import re
import sys
from pathlib import Path
from manet_var53b5q_log import features
from manet_var53b5j_log import check as old_core
from manet_var53b5o_log import diagnose as o_diag
from manet_var53b5p_log import diagnose as p_diag
from manet_var53b5i_log import check as tables

FULL=0x3ff
def diagnose(text):
    rows=list(dict.fromkeys(re.findall(r"manet-gpu: b5r [^\r\n]+",text)))
    stages={}
    bad=set()
    malformed=False
    report=[]
    for row in rows:
        stage=None
        try:
            pairs=[x.split("=",1) for x in row.split()[2:]]
            fields=dict(pairs)
            stage=int(fields["stage"],0)
            assert len(pairs)==len(fields)
            stage=int(fields["stage"],0)
            assert 0<=stage<=2 and int(fields["expected_reset"],0)==int(stage!=0)
            obs=int(fields["observed"],0)
            assert obs in (0,1)
            assert stage not in stages and stage not in bad
            if not obs:
                assert tuple(fields)==("stage","expected_reset","observed")
                stages[stage]=None
                report.append(f"Stage {stage}: guard skipped; unavailable")
                continue
            assert tuple(fields)==("stage","expected_reset","observed","valid","complete","tcs")
            v,c=int(fields["valid"],0),int(fields["complete"],0)
            raw=tuple(int(x,0) for x in fields["tcs"].split(","))
            assert len(raw)==10 and all(0<=x<=0xffffffff for x in raw)
            assert v==sum(1<<i for i,x in enumerate(raw) if x!=0xffffffff)
            assert c==sum(1<<i for i,x in enumerate(raw) if x!=0xffffffff and x&1)
            stages[stage]=(v,c,raw)
            report.append(f"Stage {stage}: valid={v:#05x}, complete={c:#05x}, pending={v&~c:#05x}, invalid={FULL&~v:#05x}")
        except (ValueError,KeyError,AssertionError):
            if stage in (0,1,2):
                bad.add(stage)
            else:
                malformed=True
            report.append("Invalid/conflicting TCS record; unavailable")
    for stage in bad:
        stages.pop(stage,None)
    return ({} if malformed else stages),report
def context_valid(text,stages,verified_features):
    """Bind diagnostic observations to q checkpoint and p sleep boundaries."""
    if not all(verified_features) or set(stages)!={0,1,2}:
        return False
    for row in re.findall(r"manet-gpu: b5p [^\r\n]+",text):
        pairs=[x.split("=",1) for x in row.split()[2:]]
        if any(len(x)!=2 for x in pairs) or len({x[0] for x in pairs})!=len(pairs):
            return False
    p,_=p_diag(text)
    if set(p)!={0,1,2} or any("RPMh=" not in p[i] for i in range(3)):
        return False
    def unique(pattern):
        # Accept byte-identical mirrored log lines; reject distinct variants.
        hits=list(dict.fromkeys(re.findall(pattern,text)))
        return text.find(hits[0]) if len(hits)==1 else -1
    q=unique(r"manet-gpu: b5q ifpc=1 sched=1 core=1 cmd=228/228 msg=24/24 live_gx_off=1[^\r\n]*")
    reset=unique(r"manet-gpu: b5f reset=1 [^\r\n]+")
    sleep=unique(r"manet-gpu: b5o first_n=[^\r\n]+")
    pp=[unique(fr"manet-gpu: b5p stage={i} expected_reset={int(i!=0)} observed=1 valid=1 [^\r\n]+") for i in range(3)]
    rr=[unique(fr"manet-gpu: b5r stage={i} expected_reset={int(i!=0)} observed=1 [^\r\n]+") for i in range(3)]
    order=[q,pp[0],rr[0],reset,pp[1],rr[1],sleep,pp[2],rr[2]]
    return min(order)>=0 and all(a<b for a,b in zip(order,order[1:]))
def classify(stages):
    if not all(s in stages and stages[s] is not None and stages[s][0]==FULL for s in range(3)):
        return "Incomplete TCS evidence; no cross-stage conclusion"
    masks=[stages[s][1] for s in range(3)]
    if masks[0]!=FULL or masks[1]!=FULL:
        return "Incomplete votes observed before sleep request; association, not confirmed cause"
    if masks[2]!=FULL:
        return "New incomplete votes observed after sleep request; association, not confirmed cause"
    return "All sampled TCS bit0 complete; does not establish sequencer completion"
if __name__=="__main__":
    text=Path(sys.argv[1]).read_text("utf8",errors="replace")
    perf,bw,drain,_=tables(text)
    _,_,power,_,_=old_core(text)
    o_results,_=o_diag(text)
    f=features(text,perf and bw)
    stages,report=diagnose(text)
    print("\n".join(report))
    print(f"IFPC/HWSCHED/CORE ACKs={f}")
    context=context_valid(text,stages,f)
    print(classify(stages) if context else "Feature/snapshot order not verified; no cross-stage conclusion")
    print(f"RSC sleep and sequencer restoration={power}, GBIF drain and removal={drain}")
    sys.exit(0 if context and power and drain and any(ok for ok,_ in o_results) else 1)
