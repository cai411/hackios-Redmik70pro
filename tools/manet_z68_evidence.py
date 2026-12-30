"""Windowed counters for the native driver. Exclude the post-gesture probe."""
import re
from collections import Counter

KEYS='lib pso tex ios direct shadow buf pass bundle draw cb submit accept reject niltex error queue'.split()


def native(text):
    rows={}
    issues=[]
    notes=[]
    steps=[]
    for line in text.splitlines():
        if line.startswith('manet-z68: step='):
            tokens=line.split()[1:]
            if len(tokens)!=len(KEYS)+1 or [t.split('=')[0] for t in tokens]!=['step']+KEYS:
                issues.append('bad counter shape')
                continue
            if not all(re.fullmatch(r'\w+=\d+',t) for t in tokens):
                issues.append('bad counter value')
                continue
            pairs={k:int(v) for k,v in (s.split('=') for s in tokens)}
            step=pairs.pop('step')
            if pairs['submit']!=pairs['accept']+pairs['reject']:
                issues.append('submission concurrent with sample')
            steps.append(step)
            rows[step]=pairs
        elif line.startswith('manet-z68: i='):
            m=re.fullmatch(r'manet-z68: i=(\d+) kind=(\w+) a=(\d+) b=(\d+) c=(\d+) rc=(-?\d+)(?: (.*))?',line)
            if m and int(m[1])<64:
                notes.append(dict(index=int(m[1]),kind=m[2],a=int(m[3]),b=int(m[4]),c=int(m[5]),
                                  rc=int(m[6]),message=m[7] or ''))
            else:
                issues.append('unparsed driver note')
    if steps!=[0,1]:issues.append('missing or replayed measurement')
    if len(notes)!=len({n['index'] for n in notes}):issues.append('repeated note')
    delta=None
    if not issues:
        diff={k:rows[1][k]-rows[0][k] for k in KEYS}
        if min(diff.values())<0:issues.append('nonmonotonic counters')
        else:delta=diff
    return dict(before=rows.get(0),after=rows.get(1),during_presenter=delta,
                evidence_issues=issues,notes=notes,
                gestures=[int(v) for v in re.findall(r'^manet-c30: auto37 up=(\d+) ',text,re.M)],
                gesture_events=re.findall(r'^manet-c30: ack37 .+pass=(\d+)\b.*fail=(\d+)',text,re.M),
                driver_receipts=dict(Counter(int(m) for m in re.findall(
                    r'^manet-z27k: method=(6|21) queue=3\b',text,re.M))))
