"""Measure c36 input readout separately from dispatch and display."""
import re,sys,json
from pathlib import Path
from manet_var53c35_log import check as gpu,distribution
def check(s):
    def rows(pattern):
        return list(dict.fromkeys(tuple(map(int,m)) for m in re.findall(pattern,s)))
    readers=rows(r'hid36 reader=(\d) qos=(-?\d+) client_null=(\d+) create_null=(\d+) unopened=(\d+) at=(\d+)')
    ups=rows(r'hid36 up=(\d+) virtual=(\d) samples=(\d+) sum=(\d+) peak=(\d+) late=(\d+) dispatch=(\d+)')
    failures=[int(x) for x in re.findall(r'hid36 virtual_failures=(\d+)',s)]
    ends=rows(r'goodix: input stop .*?down=(\d+) move=(\d+) up=(\d+) timeout=(\d+)')
    events=rows(r'input: timing n=(\d+) type=(\d) virtual=(\d) event=(\d+) read=(\d+) begin=(\d+) end=(\d+)')
    result=dict(readers=readers,ups=ups,goodix=ends,virtual_failures=max(failures,default=None),
        endpoint_read_ms=distribution([(r-e)/24000 for _,t,v,e,r,b,a in events if t in (1,3) and r>=e]),
        delivered=False)
    if not ups:return result
    total=sum(t[2] for t in ups)
    if not total or any(not n or late>n or not peak<=acc<=peak*n for _,v,n,acc,peak,late,delay in ups):return result
    result.update(samples=total,mean_read_ms=sum(t[3] for t in ups)/total/24000,
        max_read_ms=max(t[4] for t in ups)/24000,over50ms=sum(t[5] for t in ups),
        max_dispatch_ms=max(t[6] for t in ups)/24000)
    if len(readers)!=1 or len(ends)!=1:return result
    down,moves,up,to=ends[0]
    result['delivered']=bool(readers[0][0]==1 and failures and max(failures)==0 and
        all(t[1]==1 for t in ups) and down==up==len(ups) and not to and total==down+moves+up
        and [t[0] for t in ups]==[sum(x[2] for x in ups[:i+1])-1 for i in range(len(ups))])
    return result
if __name__=='__main__':
    s=Path(sys.argv[1]).read_text(errors='replace')
    print(json.dumps(dict(input=check(s),gpu=gpu(s)),indent=2))
