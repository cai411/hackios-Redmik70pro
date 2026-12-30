"""Intersect measured pre-swap windows with 1ms activity bins."""
import re

def windows(text,timing):
    events={int(p):int(at) for p,at in re.findall(r'manet-z16d: hid p=(\d+) posted=\d+ read=(\d+)',text)}
    grid={}
    for p,k,at,s in re.findall(r'manet-z56: p=([2468]) k=([0-4]) base=(\d+) bits=([0-9a-f]{256})',text):
        p,k=int(p),int(k)
        if events.get(p)!=int(at) or (p,k) in grid:return {'error':'clock mismatch or duplicate'}
        grid[p,k]=int(s[::-1],16)
    if len(grid)!=20 or text.count('manet-z56: p=')!=20:return {'error':'trace incomplete'}
    if not timing.get('rows'):return {'error':'no verified swaps'}
    def coverage(p,a,b):
        # Only count complete milliseconds inside the queried interval.
        start=max(0,(a-events[p]+999)//1000)
        end=min(1024,(b-events[p])//1000)
        if end<=start:return None
        masks=[(grid[p,k]>>start)&((1<<(end-start))-1) for k in range(5)]
        total=masks[0]|masks[1]|masks[2]|masks[3]
        gap=largest=0
        for i in range(end-start):
            gap=0 if total>>i&1 else gap+1
            largest=max(gap,largest)
        return dict(bins=end-start,any=total.bit_count(),longest_blank=largest,
                    **dict(zip(('draw','desktop','bind','finish','draw_start'),[v.bit_count() for v in masks])))
    results={}
    for p in (2,4,6,8):
        phases=timing['phases']
        phase=phases.get(p,phases.get(str(p),{}))
        held=phase.get('held')
        if not held:continue
        a,b=held['start_us'],held['stop_us']
        entries=[]
        for row in timing['rows']:
            if row['phase']!=p:continue
            start=max(a,row['end']-row['dt'])
            stop=min(b,row['begin'])
            if stop-start<8000:continue
            entries.append(dict(frame=row['frame'],gap=stop-start,offset=start-a,
                                trace=coverage(p,start,stop)))
        results[p]=dict(held=coverage(p,a,b),gaps=entries)
    return results
