"""Cross-check z85b down-only receipts without overriding the rejected session."""
from pathlib import Path
import json
import re
from manet_z20e_compare import primary, live_transcript, measure

root = Path(__file__).resolve().parents[1]
dist = root/'dist'
data = json.loads((dist/'z85b-comparison.json').read_text(encoding='utf8'))['z85b']
raw = (dist/'xnu-var53c37z85b-auto-startup-ram2c-container-t236.log').read_text(encoding='utf8',errors='replace')
text = primary(live_transcript(raw)[0])
trace = []
measure(text,trace=trace)
if not __debug__:
    raise RuntimeError('requires assertions')
partial = data['confirmed_only']
assert partial['verified'] is False and data['timing']['reason']=='unchecked swaps'
assert len(trace)==len(partial['rows'])==480
assert [r['f'] for r,t in trace if r['m'] not in (1,2)]==[partial['unchecked']]==[2400]
assert trace[0][1]['p']==2 and trace[0][0]['m']==0
assert not data['checks78'] and not data['checks79']
def post(phase):
    val, = re.findall(r'manet-z16d: hid p='+str(phase)+r' posted=([0-9]+)',text)
    return int(val)
a,b=post(8),post(9)
held=partial['phases']['8']['held']
assert trace[0][1]['done']<a and (a,b)==(held['start_us'],held['stop_us'])
assert trace[0][1]['done']<a<b<trace[-1][1]['done']
for i,(r,t) in enumerate(trace):
    assert r['f']==t['n']==2400+i and not r['bad'] and not r['err']
    if i:assert t['done']>=trace[i-1][1]['done']
window=[(r,t) for r,t in trace if a<=t['done']<b]
writes=[(r,t) for r,t in window if r['m']==1]
assert len(writes)==held['updates'] and all(r['m'] in (1,2) for r,t in window)
assert all(r['s'] and r['n'] and r['e']==0x3800+r['n'] and t['begin']<=t['end']<=t['done'] for r,t in writes)
assert all(y[0]['e']==x[0]['e']+1 for x,y in zip(writes,writes[1:]))
assert all(not r['n'] and not r['e'] and not r['px'] for r,t in window if r['m']==2)
times=[a]+[t['done'] for r,t in writes]+[b]
assert max(y-x for x,y in zip(times,times[1:]))==held['peak_gap_us']
pan=partial['pan80']
first=next(t for r,t in writes if t['begin']>=a+pan['end'])
assert (first['begin']-a,first['done']-a)==(pan['next_begin'],pan['next_write'])
assert partial['children85']['called']==partial['children85']['wraps']==1
print('Session verified: false. Down window only:',len(writes),'writes,',len(window)-len(writes),
      'duplicates, fences',writes[0][0]['e'],'to',writes[-1][0]['e'])
print('Confirmed completion offsets (us):', [t['done']-a for r,t in writes])
