"""Separate the z17 Turnip session from the preceding NativeMetal run."""
import argparse, hashlib, json, re
from pathlib import Path
from manet_var53c37z16f1_log import check as previous,primary
from manet_var53c37z16_log import cadence,frames

def live_transcript(text):
    """Skip the bounded loader_keep_replay snapshot, preserving raw line numbers.

    The unbounded final panic dump, kernel ring and partial snapshots remain
    cutoffs for primary(). Never stitch together bytes across a replay.
    """
    start = '--- kept lines (dtouch, hakios26, exec), again ---'
    end = '--- end of kept lines ---'
    timeline = '--- kept display timeline ---'
    done = '--- end of kept display timeline ---'
    lines = text.split('\n')
    spans = []
    begin = None
    state = 'live'
    for i, raw in enumerate(lines):
        s = raw.removesuffix('\r')
        if s.startswith(('== PANIC:', '--- kernel message buffer ---', '== END OF LOG ==')):
            break
        if state == 'optional':
            if s == timeline:
                state = 'timeline'
                continue
            spans.append((begin, i))
            state = 'live'
        if s == start and state == 'live':
            begin = i
            state = 'kept'
        elif s == end and state == 'kept':
            state = 'optional'
        elif s == done and state == 'timeline':
            spans.append((begin, i+1))
            state = 'live'
        elif s.startswith(('--- kept ', '--- end of kept ')):
            break
    for first, stop in spans:
        lines[first:stop] = [''] * (stop-first)
    return '\n'.join(lines), [(first+1, stop) for first, stop in spans]

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def pattern():
    h=2166136261
    for i in range(4096):
        h=((h^(0x175a0000^i))*16777619)&0xffffffff
    return f'{h:08x}'

def turnip(text):
    main=primary(live_transcript(text)[0])
    rows=[s for s in main.splitlines() if s.startswith('manet-z17: ')]
    report=dict(verified=False,events=rows,expected_hash=pattern(),vk_submit=False)
    try:
        need(len(rows)==10,'incomplete or repeated Vulkan smoke records')
        def row(n,fmt):
            m=re.fullmatch('manet-z17: '+fmt,rows[n])
            need(m,'unexpected Vulkan record '+rows[n])
            return m
        start=int(row(0,r'start=(\d+)')[1])
        need(start>0 and main.count('manet-z9: done')==1 and main.index('manet-z9: done')<main.index(rows[0]),
             'not isolated from NativeMetal')
        row(1,'loaded=1 instance=0')
        row(2,'enumerate=0 count=1')
        info=row(3,r'vendor=5143 chip=43051401 driver=18 api=(\d+) name=(Turnip Adreno \(TM\) 750.*)')
        version=int(info[1])
        need(0x402000<=version<0x800000,'unexpected Vulkan version')
        report.update(name=info[2],api=f'{version>>22}.{version>>12&1023}.{version&4095}')
        qm=row(4,r'family=(\d+) flags=([0-9a-f]+) types=(\d+) creating=1')
        need(int(qm[1])<8 and int(qm[2],16)&1 and 0<int(qm[3])<=32,'invalid graphics family')
        row(5,'logical=0')
        row(6,'graphics_queue=1')
        m=row(7,r'buffer=16384 type=(\d+) bad=0 cpu_hash='+pattern())
        need(int(m[1])<int(qm[3]),'bad memory type')
        stats=row(8,r'query=2 info=2 queues=1 alloc=(\d+) cpu=(\d+) stage=(\d+) unmap=(\d+) free=(\d+) close=1 status=(\d+)')
        count=int(stats[1])
        need(count>=2 and all(int(stats[i])==count for i in range(2,6)),'unbalanced object counts')
        report.update(allocations=count,elapsed_us=int(row(9,r'finished=1 elapsed_us=(\d+) vk_submit=0')[1]))
        need(report['elapsed_us']>0,'no duration')
        section=main[main.index(rows[0]):main.index(rows[-1])]
        events=re.findall(r'^manet-(z8k|z10k): (.*?)\r?$',section,re.M)
        report['kernel']=events
        need(events and events[0]==('z8k','create=3') and events[-1]==('z8k','retire=3 auto=0'),
             'queue was not explicitly created and retired')
        need(section.index(rows[4])<section.index('manet-z8k: create=3')<section.index(rows[5]) and
             section.index(rows[7])<section.index('manet-z8k: retire=3 auto=0')<section.index(rows[8]),
             'misordered Vulkan queue')
        live={}
        allocations=0
        tables=0
        matched=0
        for tag,s in events[1:-1]:
            need(tag=='z10k','unexpected queue')
            if m:=re.fullmatch(r'alloc=(\d+) bytes=(\d+) span=(\d+)',s):
                h,b,p=map(int,m.groups())
                need(h==4+allocations and 0<b<=262144 and not b%4096 and
                     (b+16383)&~16383==p and len(live)<4,'invalid allocation')
                live[h]=dict(size=b)
                allocations+=1
            elif m:=re.fullmatch(r'stage=(\d+) va=([0-9a-f]+) pages=(\d+) published=0',s):
                h,va,pages=int(m[1]),int(m[2],16),int(m[3])
                b=live[h]
                need('va' not in b and b['size']==pages*4096 and not va%4096 and
                     0x100000000<=va<=0x100200000-b['size'],'invalid staging aperture')
                need(all('va' not in x or x['va']>=va+b['size'] or
                         x['va']+x['size']<=va for x in live.values()),'overlapping staging ranges')
                b['va']=va
            elif m:=re.fullmatch(r'unmap=(\d+) lookups=(\d+) hash=([0-9a-f]{8})',s):
                b=live[int(m[1])]
                need('va' in b and 'unmap' not in b and int(m[2])>0,'invalid unmap')
                b['unmap']=m[3]
                if b['size']==16384 and m[3]==pattern():
                    need(section.index(rows[7])<section.index('manet-z10k: '+s),'hash before write')
                    matched+=1
            elif s=='tables_released=1 remaining=0':
                need(len(live)==1 and 'unmap' in next(iter(live.values())),'early table release')
                tables+=1
            elif m:=re.fullmatch(r'free=(\d+) auto=0 live=(\d+) refs=1',s):
                b=live.pop(int(m[1]))
                need('unmap' in b and int(m[2])==len(live),'invalid release')
            else:
                raise ValueError('unexpected kernel event '+s)
        need(not live and tables==1 and matched==1 and allocations==count,'incomplete release or kernel hash mismatch')
        report.update(verified=True,matched_bytes=16384,kernel_hash=pattern(),queue=3)
    except (ValueError,KeyError,IndexError) as e:
        report['error']=str(e)
    return report

def isolate(text):
    # The prior verifier expects precisely queues 1 and 2 and BOs 1..3.
    # Keep all primary evidence outside the explicit z17 interval. Only
    # remove matching replayed kernel events from this independent session.
    main=primary(text)
    start=main.find('manet-z17: start=')
    end=main.find('manet-z17: finished=',max(0,start))
    if start<0 or end<start:
        return text
    section=main[start:end]
    rows=set(re.findall(r'^manet-z(?:8|10)k: [^\r\n]+',section,re.M))
    def skip(m):
        s=m[0]
        if s not in rows:
            return s
        if start<=m.start()<end or (m.start()>=len(main) and 'tables_released' not in s):
            return 'z17-session '+s[6:]
        return s
    return re.sub(r'manet-z(?:8|10)k: [^\r\n]+',skip,text)

def check(text):
    text, skipped = live_transcript(text)
    t=turnip(text)
    try:
        prior=previous(isolate(text))
    except (KeyError,ValueError,IndexError,TypeError) as e:
        prior=dict(functional_z16f1=False,prior_error=str(e),display_cadence=cadence(frames(text).values()))
    returned=text.count('== PANIC:')==text.count('== PANIC: return_panic:')==1 and text.rstrip().endswith('== END OF LOG ==')
    prior.update(turnip_z17=t,returned_z17=returned,skipped_replay_lines=skipped,
                 verified_z17=bool(t['verified'] and returned and prior['functional_z16f1']))
    return prior

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('log',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    raw=args.log.read_bytes()
    r=check(raw.decode('utf8','replace'))
    r['log_sha256']=hashlib.sha256(raw).hexdigest()
    with args.output.open('x',encoding='utf8') as f:
        json.dump(r,f,indent=2)
        f.write('\n')
    for k in ['log_sha256','turnip_z17','returned_z17','functional_z16f1','verified_z17','display_cadence']:
        print(k,r[k])
