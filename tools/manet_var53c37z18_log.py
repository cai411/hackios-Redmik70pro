"""Verify z18 private transfer, full payload, fence and earlier z16f1 evidence separately."""
import argparse,hashlib,json,re
from pathlib import Path
from manet_var53c37z17_log import need,live_transcript,primary,previous,frames,cadence

SIZE=832*1792*4
SPAN=SIZE+32768
PREFIX='manet-z18: '
def transfer(text):
    main=primary(text)
    rows=[s for s in main.splitlines() if s.startswith(('manet-z18: ','manet-z18k: '))]
    report=dict(verified=False,events=rows,full_ca=False)
    try:
        need(main.count('manet-z9: done')==1,'missing native completion')
        need(main.count(PREFIX+'start=')==1 and main.count(PREFIX+'finished=')==1,'missing transfer session')
        a=main.index(PREFIX+'start=')
        b=main.index(PREFIX+'finished=')
        need(main.index('manet-z9: done')<a<b,'out of order')
        sec=main[a:].split('\n',main[a:b].count('\n')+1)
        sec='\n'.join(sec[:-1]) if len(sec)>main[a:b].count('\n')+1 else '\n'.join(sec)
        pos=0
        def expect(p):
            nonlocal pos
            hits=list(re.finditer('^manet-'+p+r'\r?$',sec,re.M))
            need(len(hits)==1 and hits[0].start()>=pos,'missing, reordered or duplicate '+p)
            pos=hits[0].end()
            return hits[0].groups()
        expect('z18: start=[1-9][0-9]*')
        expect('z18: loaded=1 instance=0')
        expect('z18: enumerate=0 count=1')
        api,=expect(r'z18: vendor=5143 chip=43051401 driver=18 api=(\d+) name=Turnip Adreno \(TM\) 750[^\r\n]*')
        need(0x402000<=int(api)<0x800000,'API')
        family,flags,types=expect(r'z18: family=(\d+) flags=([0-9a-f]+) types=(\d+) creating=1')
        need(int(family)<8 and int(flags,16)&1 and 0<int(types)<=32,'queue family')
        expect('z8k: create=3')
        expect('z18: logical=0')
        expect('z18: graphics_queue=1')
        idx,=expect(r'z18: buffer=16384 type=(\d+) bad=0 cpu_hash=1f576dc5')
        need(int(idx)<int(types),'buffer type')
        expect(r'z10k: unmap=\d+ lookups=[1-9]\d* hash=1f576dc5')
        expect(r'z18: transfer begin=[1-9]\d* storage='+str(SPAN)+' payload='+str(SIZE))
        expect('z18: recorded=1 fence_before=1')
        expect('z18: copied=0 pixels=1490944 bad=0 guard=0')
        expect('gpu: c19 submit=7 bg=0xff317091 previous=6')
        gpu,=expect(r'z18: blit=832x1792 ns=([1-9]\d*) stamp=7')
        expect('z18: copied=1 pixels=1490944 bad=0 guard=0')
        expect('z18: ticket=7 fence=7 reset=1 drain=1 removed=1 branch=0 irq=0')
        src,dst=map(int,expect(r'z18k: copy=(\d+) dst=(\d+) bytes='+str(SIZE)+' fence=7'))
        need(src!=dst,'same buffer')
        elapsed,=expect(r'z18: submit=0 wait=0 fence_after=0 elapsed_us=([1-9]\d*)')
        expect('z18: readback=1490944 bad=0 guard=0 hash=e33359c5')
        expect('z18k: released=0 total=0')
        expect('z8k: retire=3 auto=0')
        counts=expect(r'z18: query=2 info=2 queues=1 alloc=(\d+) cpu=(\d+) stage=(\d+) unmap=(\d+) free=(\d+) close=1 status=\d+')
        expect(r'z18: finished=1 elapsed_us=[1-9]\d* vk_transfer_verified=1')
        need(len(set(counts))==1 and int(counts[0])>=6,'unbalanced counts')
        need(len(re.findall('^manet-z8k:',sec,re.M))==2,'unexpected queue event')
        need(not re.search(r'failed |rejected=|incompatible |dlopen failed|missing ', '\n'.join(rows)),'reported error')
        live={}
        allocations=peak=peak_bytes=0
        copy_seen=False
        # IOLog truncates the framebuffer timing line at its output limit.
        # Accept only the exact joined allocator suffix, never a replay or
        # arbitrary embedded text. The allocation and all counts still match.
        sec,joined=re.subn(r'^MiniIOMobileFramebuffer: from one frame to the next: [0-9][^\r\n:]*; [0-9]+ pause(?=manet-z10k: alloc=\d+ bytes=\d+ span=\d+\r?$)',
                           '',sec,flags=re.M)
        report['joined_allocations']=joined
        for event in re.findall(r'^manet-(?:z10k|z18k): ([^\r\n]*)',sec,re.M):
            if m:=re.fullmatch(r'alloc=(\d+) bytes=(\d+) span=(\d+)',event):
                h,n,span=map(int,m.groups())
                need(h==4+allocations and 0<n<=8388608 and n%4096==0 and span==(n+16383)&~16383,'alloc')
                live[h]=dict(n=n,span=span)
                allocations+=1
                peak=max(peak,len(live))
                peak_bytes=max(peak_bytes,sum(x['span'] for x in live.values()))
                need(peak<=32 and peak_bytes<=33554432,'heap capacity')
            elif m:=re.fullmatch(r'reserve=(\d+) va=([0-9a-f]+) bytes=(\d+)',event):
                h,va,n=int(m[1]),int(m[2],16),int(m[3])
                obj=live[h]
                need('va' not in obj and n==obj['n'] and va%4096==0 and
                     0x100000000<=va<=0x102000000-n,'range')
                need(all('va' not in x or x['va']>=va+n or x['va']+x['n']<=va for x in live.values()),'alias')
                obj['va']=va
            elif m:=re.fullmatch(r'unmap=(\d+) lookups=[1-9]\d* hash=([0-9a-f]{8})',event):
                obj=live[int(m[1])]
                need('va' in obj and 'hash' not in obj,'unmap')
                obj['hash']=m[2]
            elif event==f'copy={src} dst={dst} bytes={SIZE} fence=7':
                need(not copy_seen and all(live[h]['n']==SPAN and 'va' in live[h] and 'hash' not in live[h]
                                           for h in (src,dst)),'copy ownership')
                copy_seen=True
            elif m:=re.fullmatch(r'free=(\d+) auto=0 live=(\d+) refs=1',event):
                obj=live.pop(int(m[1]))
                need('hash' in obj and len(live)==int(m[2]),'retirement')
            elif event=='released=0 total=0':
                need(len(live)==1 and 'hash' in next(iter(live.values())),'premature release')
            else:
                raise ValueError('unexpected event '+event)
        need(allocations==int(counts[0]) and not live and copy_seen,'incomplete ownership')
        report.update(verified=True,allocations=allocations,peak_slots=peak,peak_bytes=peak_bytes,
                      source=src,destination=dst,blit_ns=int(gpu),submit_wait_us=int(elapsed),
                      verified_bytes=SIZE,hash='e33359c5',fence=7)
    except (KeyError,IndexError,ValueError) as e:
        report['error']=str(e)
    return report

def check(raw):
    text,spans=live_transcript(raw)
    main=primary(text)
    result=transfer(text)
    a=main.find(PREFIX+'start=')
    b=main.find(PREFIX+'finished=',max(a,0))
    prior=text
    if a>0 and b>a:
        prior=text[:a]+re.sub(r'^manet-(z8k|z10k):',r'transfer-\1:',text[a:b],flags=re.M)+text[b:]
    try:
        report=previous(prior)
    except (ValueError,IndexError,KeyError,TypeError) as error:
        report=dict(functional_z16f1=False,prior_error=str(error),display_cadence=cadence(frames(main).values()))
    returned=raw.count('== PANIC:')==raw.count('== PANIC: return_panic:')==1 and raw.rstrip().endswith('== END OF LOG ==')
    report.update(skipped_replay_lines=spans,transfer_z18=result,returned_z18=returned,
                  verified_z18=bool(returned and result['verified'] and report['functional_z16f1']))
    return report
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('log',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    data=args.log.read_bytes()
    report=check(data.decode('utf8','replace'))
    report['log_sha256']=hashlib.sha256(data).hexdigest()
    with args.output.open('x') as f:json.dump(report,f,indent=2)
    for k in ('returned_z18','functional_z16f1','verified_z18','transfer_z18','display_cadence'):
        print(k,report[k])
