"""Separate live warm-up, copy, QuartzCore output, and physical display evidence."""
from pathlib import Path
import argparse,hashlib,json,re
from manet_var53c37z19_log import check as prior,live_transcript,primary,need,FB_PREFIX
from manet_z20_prime import valid_prime

def warmup(text):
    main=primary(live_transcript(text)[0])
    proof={'confirmed':False}
    try:
        def row(pattern):
            found=list(re.finditer('^manet-'+pattern+r'\r?$',main,re.M))
            need(len(found)==1,'missing or duplicated '+pattern)
            return found[0]
        prime=row(r'z4a: prime ms=(\d+) due=(\d+) at=(\d+)')
        ms,due,at=map(int,prime.groups())
        need('manet-z20: ready prime ' in main and valid_prime(main,ms,due),'missing z20 readiness')
        show=row(r'c30: showV n=1 f=(\d+) sid=(\d+) used=1 read=16 bad=0 take=(\d+) done=(\d+) waitX=\d+')
        gate=row(r'z15b: gate plan=(\d+) due=(\d+) ms=(\d+) shown=(\d+)')
        down=row(r'z4: down ms=(\d+) due=(\d+) at=(\d+)')
        f,sid,take,done=map(int,show.groups())
        plan,scheduled,start,shown=map(int,gate.groups())
        actual,requested,when=map(int,down.groups())
        need(prime.start()<show.start()<gate.start()<down.start(),'warmup ordering')
        need(f==shown>0 and sid>0 and 0<at<=take<=done<when,'warmup identity or timing')
        need(plan==int(row(r'z20: ready prime plan=(\d+) ms=\d+ due=\d+')[1]) and
             scheduled==requested==due and due<=start==actual<plan+1500,'warmup deadline')
        need('manet-z15b: timeout' not in main and 'auto37 stop=' not in main,'gesture stopped')
        proof.update(confirmed=True,frame=f,prime_lead_ms=due-ms,shown_lead_us=when-done)
    except ValueError as exc:
        proof['error']=str(exc)
    return proof

def retirement(text):
    main=primary(live_transcript(text)[0])
    proof=dict(verified=False,events=re.findall(r'^manet-z20g: ([^\r\n]+)',main,re.M))
    def one(pattern):
        hits=list(re.finditer('^manet-'+pattern+r'\r?$',main,re.M))
        need(len(hits)==1,'expected one '+pattern)
        return hits[0]
    try:
        copy=one(r'z18k: copy=([1-9]\d*) dst=([1-9]\d*) bytes=5963776 fence=7')
        read=one('z19: readback=1490944 bad=0 guard=0 hash=e33359c5')
        gate=one(r'z20g: retired=(\d+) objects=(\d+) base=(\d+) live=(\d+) us=(\d+)')
        ok,gone,base,live,delay=map(int,gate.groups())
        proof.update(wait_us=delay,base=base,live=live,objects=gone)
        need(ok==1 and gone==2 and live<=base,'copy resources still live')
        begin=one('z20: begin offscreen=828x1792 row=3328')
        need(copy[1]!=copy[2] and copy.start()<read.start()<gate.start()<begin.start(),'copy sequence')
        for handle in copy.groups():
            free=one('z10k: free='+handle+r' auto=0 live=\d+ refs=\d+')
            need(read.start()<free.start()<gate.start(),'release out of order')
        proof['verified']=True
    except ValueError as exc:
        proof['error']=str(exc)
    return proof

def surface_free(main, handle):
    """Accept a complete free line, or a release inside one verified batch.

    The live console may print the kernel free between 'fence' and '=' in
    the user's batch line. Require both halves and the matching D31 record.
    Never edit the input transcript or count replayed or duplicate releases.
    """
    label = 'manet-z10k: free=' + handle
    need(len(re.findall(label + r'(?!\d)', main)) == 1, 'ambiguous surface free')
    event = label + r' auto=0 live=\d+ refs=\d+'
    plain = re.search('^' + event + r'\r?$', main, re.M)
    if plain:
        return plain.start(), False
    joined = re.search(
        r'^manet-z16d: batch=([1-9]\d*) count=[12] linear=[01] src=([1-9]\d*) '
        r'sourceSid=([1-9]\d*) seq=([1-9]\d{0,2}) f=\2 sid=\3 fence(' +
        event + r')\r?\n=([1-9]\d{0,4})\r?$', main, re.M)
    need(joined is not None, 'missing complete surface free')
    batch, frame, sid, seq, _, fence = joined.groups()
    need(2 <= int(seq) <= 900 and int(fence) == 0x3800 + int(seq), 'batch fence')
    need(main.count('manet-z16d: batch=' + batch + ' ') == 1, 'ambiguous batch')
    rows = re.findall(r'^manet-c30: D31 [2-9] ' + frame + r' ([^\r\n]*)\r?$', main, re.M)
    need(len(rows) == 1 and re.fullmatch(
        rf'{sid} 1 [1-4] {seq} {fence} [1-9]\d*(?: \d+){{18}}', rows[0]),
        'missing or incorrect batch frame')
    return joined.start(5), True


def surface_import(text):
    main=primary(live_transcript(text)[0])
    proof=dict(mapped=False,released=False)
    try:
        def one(rx):
            hits=list(re.finditer('^manet-'+rx+r'\r?$',main,re.M))
            need(len(hits)==1,'expected one '+rx)
            return hits[0]
        begin=one('z20: begin offscreen=828x1792 row=3328')
        take=one(r'z20k: import=([1-9]\d*) sid=([1-9]\d*) bytes=5963776')
        h,sid=take.groups()
        stage=one('z18k: reserve='+h+r' va=([0-9a-f]+) bytes=5963776')
        addr=int(stage[1],16)
        need(0x100000000<=addr<=0x102000000-5963776 and addr%4096==0,'surface outside aperture')
        ready=one('z20: surface='+sid+' imported=1')
        need(begin.start()<take.start()<stage.start()<ready.start(),'surface identity/order')
        need(not re.search('^manet-z10k: (?:free|unmap)='+h+' ',main[:ready.start()],re.M),'early release')
        need(not re.search('^manet-z20k: drop='+h+' ',main[:ready.start()],re.M),'early drop')
        proof.update(mapped=True,handle=int(h),sid=int(sid))
        need(main.count('manet-z20k: drop=')==1,'ambiguous surface release')
        drop=re.search(rf'^(?:{FB_PREFIX})?manet-z20k: drop={h} sid={sid}\r?$',main,re.M)
        need(drop is not None,'missing surface release')
        at,joined=surface_free(main,h)
        need(ready.start()<drop.start()<at,'surface retirement order')
        if joined:proof['interleaved_free']=True
        proof['released']=True
    except ValueError as error:
        proof['error']=str(error)
    return proof

def layers(text):
    main=primary(live_transcript(text)[0])
    rows=re.findall(r'^manet-z20: (?!ready prime )([^\r\n]+)',main,re.M)
    proof=dict(events=rows,offscreen_match=False,desktop_composition=False,presented_fps=None)
    for line in rows:
        match=re.fullmatch(r'surface=(\d+) imported=([01])',line)
        if match:
            proof['surface_id']=int(match[1])
            proof['imported']=bool(int(match[2]))
    # A matching image alone cannot identify its producer.
    if len(rows)>=7 and rows[0]=='begin offscreen=828x1792 row=3328' and re.fullmatch(r'surface=\d+ imported=[01]',rows[1]):
        if proof['imported'] and not proof['surface_id']:return proof
        if not proof['imported'] and not rows[2].startswith('offscreen only, import unavailable '):return proof
        steps=rows[2 if proof['imported'] else 3:]
        proof['offscreen_match']=bool(len(steps)==5 and steps[0].startswith('step=renderer ') and steps[1].startswith('step=encoded ')
            and steps[2]=='tail=4 error=-' and re.fullmatch(r'offscreen pixels=1483776 bad=0 padding=0 hash=[0-9a-f]{8}',steps[3])
            and steps[4].startswith('step=end ') and 'manet-z19: missing ' not in main)
    return proof

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('log',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    raw=args.log.read_bytes()
    text=raw.decode('utf8','replace')
    report=prior(text)
    report.update(warmup_z20=warmup(text),layers_z20=layers(text),surface_z20=surface_import(text),retirement_z20=retirement(text),
                  log_sha256=hashlib.sha256(raw).hexdigest())
    with args.output.open('x') as f: json.dump(report,f,indent=2)
    print('return',report['returned_z19'],'copy',report['metal_z19']['verified'],'previous',report['functional_z16f1'])
    print(report['warmup_z20'],report['layers_z20'],report['surface_z20'])
    print('sampled completions only', {k:(v['n'],v['fps']) for k,v in report['display_cadence'].items()})
