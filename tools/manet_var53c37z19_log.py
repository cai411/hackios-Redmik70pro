"""Keep Metal copy validation independent of GPU composition and presentation."""
import argparse,hashlib,json,re
from pathlib import Path
from manet_var53c37z17_log import need,live_transcript,primary,previous,cadence,frames
from manet_var53c37z18_log import SIZE,SPAN

# Known 191-byte truncation of the ASCII frame statistics. Match both the
# length and the entire format. No replay marker or second event can fit.
FB_PREFIX=(r'(?=[ -~]{191}manet-)MiniIOMobileFramebuffer: from one frame to the next: '
           r'\d+ times under 10 ms, \d+ under 18, \d+ under 26, \d+ under 35, '
           r'\d+ longer \(the longest \d+ ms\); half under \d+ ms, '
           r'95 in 100 under \d+ ms; \d+ pau(?:s(?:es?)?)?')

def metal(text):
    main=primary(live_transcript(text)[0])
    # The framebuffer diagnostic is clipped at 191 ASCII bytes, sometimes
    # losing its newline. Only split the exact device record after that cut.
    main,joined=re.subn(
        r'^(?=MiniIOMobileFramebuffer: from one frame to the next: )([ -~]{191})'
        r'(?=manet-z19: device=Turnip Adreno \(TM\) 750 \(raytracing disabled\) class=NativeBridgeMetalDevice at=\d+\r?$)',
        r'\1\n',main,flags=re.M)
    main,overlap=re.subn(
        '^('+FB_PREFIX+r')(?=manet-z19: (?:loaded=1 runtime=[0-9a-f]{32} at=\d+|'
        r'after=4 elapsed_us=[1-9]\d* status=c1/0 d1 p0 x0 R0 D0 F0 M0 C0 B1  \| )\r?$)',
        r'\1\n',main,flags=re.M)
    # A delayed newline can also hide the completion in the live log.
    # Require exactly one before and one after record, even if a duplicate
    # was joined to some other (unrecognized) line.
    main,completion=re.subn(
        '^('+FB_PREFIX+r')(?=manet-z18: copied=1 pixels=1490944 bad=0 guard=0\r?$)',
        r'\1\n',main,flags=re.M)
    evidence=re.findall(r'^manet-z(?:18k?|19): [^\r\n]*',main,re.M)
    result=dict(verified=False,events=evidence,full_ca=False,presented_fps=None,joined_device_lines=joined)
    result['joined_copy_lines']=overlap
    result['joined_completion_lines']=completion
    pos=0
    def one(pattern):
        nonlocal pos
        matches=list(re.finditer('^manet-'+pattern+r'\r?$',main,re.M))
        need(len(matches)==1 and matches[0].start()>=pos,'missing, repeated or unordered '+pattern)
        pos=matches[0].end()
        return matches[0].groups()
    try:
        one('z9: done')
        start,=one(r'z19: start=(\d+)')
        runtime,opened=one(r'z19: loaded=1 runtime=([0-9a-f]{32}) at=(\d+)')
        result['runtime']=runtime
        refused=re.search(r'^manet-z19: device failed ([^\r\n]+)',main[pos:],re.M)
        if refused:
            reason=refused[1]
            for offset,chunk in re.findall(r'^manet-z19: detail offset=(\d+) ([^\r\n]+)',main[pos:],re.M):
                need(len(reason.encode())==int(offset),'incomplete device error')
                reason+=chunk
            result['device_error']=reason
            raise ValueError('Metal device creation failed')
        one('z8k: create=3')
        device,cls,ready=one(r'z19: device=(.+) class=(\S+) at=(\d+)')
        need(0<int(start)<int(opened)<int(ready),'bootstrap timestamps')
        result.update(runtime=runtime,device=device,device_class=cls,open_us=int(ready)-int(start))
        one('z19: blit='+str(SIZE)+' before=0')
        need(main.count('manet-z18: copied=')==2,'missing or repeated copy state')
        one('z18: copied=0 pixels=1490944 bad=0 guard=0')
        one('gpu: c19 submit=7 bg=0xff317091 previous=6')
        gpu,=one(r'z18: blit=832x1792 ns=([1-9]\d*) stamp=7')
        one('z18: copied=1 pixels=1490944 bad=0 guard=0')
        one('z18: ticket=7 fence=7 reset=1 drain=1 removed=1 branch=0 irq=0')
        src,dst=one(r'z18k: copy=(\d+) dst=(\d+) bytes='+str(SIZE)+' fence=7')
        need(src!=dst,'duplicate buffer')
        for h in (src,dst):
            pattern=r'^manet-z18k: reserve='+h+r' va=([0-9a-f]+) bytes='+str(SPAN)+r'\r?$'
            need(len(re.findall(pattern,main[:pos],re.M))==1,'missing full-size reservation')
            need(not re.search(r'^manet-z10k: (?:free|unmap)='+h+' ',main[:pos],re.M),'early retirement')
        elapsed,=one(r'z19: after=4 elapsed_us=([1-9]\d*) status=[^\r\n]*')
        one('z19: readback=1490944 bad=0 guard=0 hash=e33359c5')
        one('z19: finished=1')
        need(not any('failed' in line.split(' status=')[0] or 'missing ' in line or 'exception=' in line for line in evidence),'reported failure')
        result.update(verified=True,gpu_ns=int(gpu),commit_us=int(elapsed),bytes=SIZE,fence=7)
    except ValueError as exc:
        result['error']=str(exc)
    return result

def check(raw):
    text,skipped=live_transcript(raw)
    main=primary(text)
    m=metal(text)
    start=main.find('manet-z19: start=')
    prior=text
    if start>0:
        prior=text[:start]+re.sub(r'^manet-(z8k|z10k):',r'bridge-\1:',text[start:],flags=re.M)
    try:
        report=previous(prior)
    except (ValueError,IndexError,KeyError,TypeError) as exc:
        report=dict(functional_z16f1=False,prior_error=str(exc),display_cadence=cadence(frames(main).values()))
    returned=raw.count('== PANIC:')==raw.count('== PANIC: return_panic:')==1 and raw.rstrip().endswith('== END OF LOG ==')
    report.update(skipped_replay_lines=skipped,metal_z19=m,returned_z19=returned,
                  verified_z19=bool(returned and m['verified'] and report['functional_z16f1']))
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
    for k in ('returned_z19','functional_z16f1','verified_z19','metal_z19','display_cadence'):
        print(k,report[k])
