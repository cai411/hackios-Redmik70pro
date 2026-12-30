"""Require prewarm, notification and a live frame within the same fourth wake."""
from pathlib import Path
import re,sys
from manet_var53c24_log import stream,batches

def active(part,rows):
    control=[i for i,r in enumerate(rows) if r.startswith('c24a ')]
    if len(control)!=2:return
    i,j=control
    if not i or j!=i+1 or j+1>=len(rows):return
    if not rows[i-1].startswith('c1 fence=4 actual=4 r=40 w=40 ') or not rows[j+1].startswith('c23 batch=0 '):return
    result=stream(part,rows)
    if not result or not result['during_gpu']:return
    rows[i:j+1]=[]
    return dict(result,ready_before_display=True)

def check(text):
    return batches(text,stream=active,prewarm=True)

if __name__=='__main__':
    result=check(Path(sys.argv[1]).read_text('utf8',errors='replace'))
    print(result)
    sys.exit(int(not result['verified']))
