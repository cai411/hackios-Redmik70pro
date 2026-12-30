"""Verify cumulative IOHID dispatch acknowledgements independently of console lines."""
import re
from manet_var53c37auto_log import check as prior

def check(s):
    r=prior(s)
    fields='pid raw merge drop wake pass down move up fail live late peak_us'.split()
    pat='ack37 '+' '.join(k+r'=(\d+)' for k in fields)
    rows=list(dict.fromkeys(tuple(map(int,x)) for x in re.findall(pat,s)))
    r['acks']=[dict(zip(fields,x)) for x in rows]
    r['console_queue']=r.pop('queue_verified')
    r['console_hid']=r.pop('hid_verified')
    q=(len(rows)==3 and len(r['armed'])==1 and r['input']['goodix']==[(0,0,0,0)]
       and [(i,n) for i,ms,n in r['sent']]==[(0,26),(1,26),(2,26)]
       and 'auto37 stop=' not in s and 'ack_error=' not in s)
    hid=q and r['armed'][0][1]==1 and not r['input']['virtual_failures']
    prev=[0]*len(fields)
    for i,row in enumerate(rows,1):
        pid,raw,m,d,w,p,dn,mv,up,fail,live,late,peak=row
        q=q and pid==rows[0][0]>0 and raw==i*26==m+d+w+p and late<=raw and all(
            x>=y for x,y in zip(row,prev))
        hid=hid and dn==up==i and mv+2*i==p and not (d or w or fail or live) and m-prev[2]<=22
        prev=row
    r.update(queue_verified=bool(q),hid_verified=bool(q and hid))
    return r
