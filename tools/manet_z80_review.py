"""Read the one retained transcript. Never count snapshots as panel frames."""
from pathlib import Path
import json,re
from manet_z20e_compare import inspect,DIST,primary,live_transcript

def counters(text,key):
    lines=re.findall(re.escape(key)+r'([a-zA-Z0-9_]+=+[0-9]+(?: [a-zA-Z0-9_]+=[0-9]+)*)',text)
    if len(lines)!=1:return None
    return {k:int(v) for k,v in re.findall(r'([a-zA-Z0-9_]+)=(\d+)',lines[0])}

def verify_target(stats):
    # Keep the original swap-boundary verdict intact. A driver write
    # interval does not establish a CA frame or a multi-plane swap.
    q=stats['lookups']
    k,u,t,img,clip=(stats[key] for key in ('submitted','sent','begins','image_calls','seen'))
    if not all((q,k,u,t,img,clip)):
        return {'verified':False,'reason':'missing counters'}
    jobs=stats.get('two_row',dict(count=0,area=0))
    if img['image_jobs'] or clip['sent']!=jobs['count'] or img['packed_rows']%128:
        return {'verified':False,'reason':'unattributed jobs'}
    packed=img['packed_rows']//128
    live=stats.get('mixed') or dict(ok=0,attempt=0,area=0,used=0,applied=0,reject=0)
    plane=stats.get('trials') or dict(ok=0,jobs=0,whole=0,equal=0,pixels=0)
    current=stats.get('current76',{})
    upstream=stats.get('intermediate100',{}).get('applied',0)
    checks={
        'plane':plane['whole']<=plane['ok']==plane['jobs']<=2+stats.get('full_reserve',0) and plane['equal']<=plane['ok']
                and plane['pixels']>=plane['whole']*828*1792,
        'live':live['applied']+live['reject']==live['ok']==live['attempt']<=(48 if stats.get('direct47') else 6)
               and 32*live['applied']<=live['used']<=828*live['applied']
               and live['used']<=live['area']<=828*live['ok'],
        'kernel': k['submitted']==k['done']==u['sent']==u['ok']==u['audit']
                  and not (k['timeout'] or u['bad'] or u['failed']),
        'counts': sum(r['ok'] for r in current.values())+packed+jobs['count']+live['ok']+t['audited']+q['ready']+plane['ok']+upstream==u['sent']
                  and q['whole']<=q['ready']==q['jobs'] and t['sent']==t['audited'],
        'target': q['multi']<=q['direct']<=q['bound']<=q['lookups'] and
                  q['hits']<=q['bound'] and q['hits']<=q['pixels']<=828*q['hits']
                  and (not q['hits'] or q['ready']>0),
    }
    area=u['pixels']-sum(r['area'] for r in current.values())-jobs['area']-packed*32768-t['pixels']-live['area']-(stats['rect52']['area'] if stats.get('rect52') else plane['ok']*828*1792)
    area-=upstream*828*1792
    checks['area']=k['pixels']==u['pixels'] and (
        q['whole']*828*1792+(q['ready']-q['whole'])*1024<=area<=q['ready']*828*1792)
    if stats.get('sparse'):
        checks['selected_area']=stats['sparse']['area']==area
    return dict(verified=all(checks.values()),checks=checks,packed=packed,target_pixels=area)

def gesture_evidence(raw):
    # The panic replay can duplicate the live messages or retain missing
    # lines. Require the sequence and the final ACK within a single stream.
    segments=raw.split("== PANIC:",1)
    checks=[]
    for part in segments:
        up=list(re.finditer(r'manet-c30: auto37 up=(\d+) ms=(\d+) count=26\b',part))
        if [m[1] for m in up]!=list("0123"):
            continue
        corner=re.findall(r'manet-z70: upper-right x=(\d+) y=(\d+) ms=(\d+)',
                          part[up[2].end():up[3].start()])
        point=list(map(int,corner[0])) if len(corner)==1 else None
        ack=re.search(r'manet-c30: ack37 pid=\d+ raw=104 merge=0 drop=0 wake=\d+ pass=104 down=4 move=96 up=4 fail=0\b',
                      part[up[3].end():])
        checks.append(dict(complete=bool(ack),start=point,corner_verified=bool(ack and point
            and point[:2]==[57671,300] and int(up[2][2])<point[2]<int(up[3][2]))))
    return dict(streams=checks,
                abort_pids=sorted({int(x) for x in re.findall(r'userabort: Spotlight\[(\d+)\] aborts',raw)}),
                crash_pids=sorted({int(x) for x in re.findall(r'hakios: crash Spotlight\[(\d+)\]',raw)}))

def diagnose76(data,text):
    """Cross-check 816-column packets against gesture counters and driver time.
    A shared time window is not proof that a polygon reached that display write.
    """
    from manet_z55_timing import correlate
    from manet_z20e_compare import measure
    from manet_z20_timing import interval_rows
    client=data['display72'].get('manet-ca23: sent=')
    if not client or not all(data['current76'].values()):return
    timing=data.get('timing',{})
    if not timing.get('rows') and data.get('confirmed_only'):
        trace=[]
        measure(text,trace=trace)
        timing=interval_rows(text,trace)
    jobs=correlate(text,client,timing)
    result=data['continuity76']=dict(errors=list(jobs['errors']),phases={})
    candidates=[j for j in jobs['jobs'] if j['w']==816 and j['h']>=(3 if 'scaled77' in data else 11) and not j['queue']]
    result['packet_count']=len(candidates)
    for p,c in data['current76'].items():
        n=c['jobs']
        work,candidates=candidates[:n],candidates[n:]
        if (len(work)!=n or any(j['g']!=1+(p==8) for j in work) or
             sum(j['w']*j['h'] for j in work)!=c['area'] or
             sum(j['us'] for j in work)!=c['us'] or max((j['us'] for j in work),default=0)!=c['peak']):
            result['errors'].append(f'ambiguous packet association {p}')
            continue
        held=timing.get('phases',{}).get(p,{}).get('held')
        if not held:continue
        a,b=held['start_us'],held['stop_us']
        writes=[r['end'] for r in timing['rows'] if r['fence'] and a<=r['end']<b]
        gaps=list(zip([a]+writes,writes+[b]))
        concurrent=sum(any(l<=j['end']<r for j in work) for l,r in gaps[:-1])
        result['phases'][p]=dict(writes=len(writes),write_intervals_with_completion=concurrent,
            peak_gap_us=max(r-l for l,r in gaps),job_numbers=[j['job'] for j in work],
            starts_us=[j['start']-a for j in work],outside=sum(not a<=j['start']<b for j in work))
    if candidates:result['errors'].append('extra 816-wide packets')

def evidence78(data,text):
    from manet_z23_layers import record
    lines=text.splitlines()
    gpu=data['samplers78']={}
    clocks=data['first78']={}
    check=data['checks78']=[]
    events=[dict(id=int(i),start=int(a),end=int(b),cpu=int(cpu)) for i,a,b,cpu in re.findall(
        r'^manet-z78e: id=(\d+) start=(\d+) end=(\d+) cpu=(\d+)',text,re.M)]
    try:
        k=record(lines,'manet-c30: CA22 k ','submitted done timeout pixels')
        k23=record(lines,'manet-c30: CA23 k ','submitted done timeout pixels')
        gpu['kernel']=k
        tot=area=0
        for p in (4,6,8):
            gpu[p]={}
            for m in (0,1):
                a=record(lines,f'manet-z78: p={p} mask={m} ',
                    'seen eligible locked plan submitted done area failed peak checked diff stale uses px filtered partial geometry rows')
                gpu[p]['alpha' if m else 'texture']=a
                if not (a['submitted']==a['done']<=2 and not a['failed'] and a['area']==828*a['rows']
                        and a['diff']<=a['checked'] and a['eligible']+a['locked']<=a['seen']
                        and a['checked']+a['uses']+a['stale']<=a['geometry']<=a['eligible']
                        and (64 if m else 96 if 'manet-z79s: ' in text else 513)*a['uses']<=a['px']<=828*a['uses']
                        and a['filtered']<=a['px'] and a['partial']<=a['uses']
                        and (not a['uses'] or (a['checked']>a['diff'] and a['done']))):
                    check.append(f'sampler counters {p} {m}')
                tot+=a['done']
                area+=a['area']
            markers=record(lines,f'manet-z78t: p={p} ','draw desktop bind finish')
            hid=re.findall(rf'manet-z16d: hid p={p} posted=(\d+) read=(\d+) start=(\d+) end=(\d+)',text)
            up=re.findall(rf'manet-z16d: hid p={p+1} posted=(\d+)',text)
            if len(hid)!=1 or len(up)!=1:
                check.append(f'incomplete touch {p}')
                continue
            origin=int(hid[0][0])
            a=clocks[p]={k:v-origin if v else None for k,v in markers.items()}
            a['delivered']=int(hid[0][3])-origin
            a['slow']=[]
            for e in events:
                if not origin<=e['start']<int(up[0]):continue
                wall=e['end']-e['start']
                a['slow'].append(dict(id=e['id'],at=e['start']-origin,wall=wall,cpu=e['cpu'],
                    off_cpu_estimate=wall-e['cpu'] if 0<e['cpu']<=wall else None))
        if not (k['submitted']==k['done']==tot and k['pixels']==area and not k['timeout']
                and tot+k23['submitted']<=96):
            check.append('shared GPU queue')
    except ValueError as err:
        check.append(str(err))

def move_window78(data):
    """Time association only. A fenced write may belong to another animation."""
    t=data.get('timing',{})
    h=t.get('phases',{}).get(8,{}).get('held')
    moves=data.get('moves59',[])
    if not h or not t.get('rows') or len(moves)!=24:
        return {'error':'missing verified drag'}
    a,b=h['start_us'],h['stop_us']
    if not all(i==j and a<=p<=r<=s<=e<b and (not j or moves[j-1][1]<p)
               for j,(i,p,r,s,e) in enumerate(moves)):
        return {'error':'invalid move order'}
    move=moves[0][-1]
    rows=[r for r in t['rows'] if r['fence'] and a<=r['end']<b]
    first=next((r for r in rows if r['begin']>=move),None)
    if first is None:
        return {'error':'no new draw after move'}
    start,end=first['begin'],first['end']
    if not move<=start<=end:
        return {'error':'invalid draw interval'}
    events=data.get('first78',{}).get(8,{}).get('slow',[])
    contained=[e for e in events if move<=a+e['at'] and a+e['at']+e['wall']<=start]
    return dict(delivered_us=move-a,before_move_writes=sum(r['end']<move for r in rows),
                frame=first['frame'],begin_us=start-a,end_us=end-a,
                wait_us=start-move,draw_to_write_us=end-start,total_us=end-move,
                moves_before_draw=sum(m[-1]<start for m in moves),
                slowest_event=max(contained,key=lambda e:e['wall'],default=None))

def evidence79(data,text):
    from manet_z23_layers import record
    lines=text.splitlines()
    extra=data['checks79']=[]
    try:
        cc=data['control79']=record(lines,'manet-z79: ','ups hook status loaded views warm start end cpu layout page')
        ops=data['ops79']={i:record(lines,f'manet-z79t: op={i} ','count first total peak') for i in range(4)}
        if cc['ups']!=4 or not 0<=cc['warm']<=ops[3]['count']:
            extra.append('warmup phase')
        if any(r['peak']>r['total'] or bool(r['count'])!=bool(r['first']) for r in ops.values()):
            extra.append('callback time')
        stamps={int(p):int(ts) for p,ts in re.findall(r'manet-z16d: hid p=([78]) posted=(\d+)',text)}
        if cc['start'] and 7 in stamps and 8 in stamps:
            cc['outside_drag']=stamps[7]<=cc['start']<=cc['end']<stamps[8]
            cc['before_down']=stamps[8]-cc['end']
            cc['elapsed']=cc['end']-cc['start']
            if not cc['outside_drag']:extra.append('warmup overlaps drag')
        for p in (4,6,8):
            for m,key in enumerate(('texture','alpha')):
                r=record(lines,f'manet-z79s: p={p} mask={m} ','short patch corrected')
                a=data['samplers78'][p][key]
                if max(r['corrected'],r['short'])>a['px'] or r['patch']>a['checked']*8 or r['corrected']>8*a['uses']:
                    extra.append(f'patched pixels {p} {key}')
                a.update(r)
                a['gpu_only']=a['px']-r['corrected']
    except (KeyError,ValueError) as err:
        extra.append(str(err))

def reuse82(data,text):
    from manet_z23_layers import record
    lines=text.splitlines()
    result=data['reuse82']={}
    for p in (4,6,8):
        result[p]={}
        for mask,key in enumerate(('texture','alpha')):
            try:
                r=record(lines,f'manet-z82: p={p} mask={mask} ','previous px corrected')
                a=data['samplers78'][p][key]
                hits,px,fix=r['previous'],r['px'],r['corrected']
                if not (hits<=a['uses'] and (64 if mask else 96)*hits<=px<=min(a['px'],828*hits)
                        and fix<=min(a['corrected'],8*hits) and px-fix<=a['gpu_only']
                        and (not hits or a['done']==2)):
                    data['checks79'].append(f'previous strip counters {p} {mask}')
                r['gpu_only']=px-fix
                result[p][key]=r
            except (ValueError,KeyError) as e:
                data['checks79'].append(str(e))


def diagnostics80(data,text,ver):
    # Keep the original two-texture test. A z28 anchored row may have a
    # single exact texture and the live background supplied by the caller.
    from manet_z23_layers import record
    lines=text.splitlines()
    try:
        t=record(lines,'manet-ca24: ','begins invalid samples exact pairs conflicts complete sent audited rows first reuse pixels chains chain_ok skipped nomem linked chain_first chain_reuse')
        anchor=record([s for s in lines if s.startswith('manet-z28: anchored=')],'manet-z28: ','anchored submitted hits pixels peak area')
        inputs=record([s for s in lines if s.startswith('manet-z28: fg=')],'manet-z28: ','fg bg both acc inplace changed matrix proj outputs')
        inset=record(lines,'manet-z30: ','rows jobs ready hits pixels covered w h')
        bucket=record(lines,'manet-z26: bucket ','samples exact pairs jobs hits')
        data['anchor80']=dict(pairs=t['pairs'],exact=t['exact'],selected=anchor['anchored'],
            both=inputs['both'],inset=inset['rows'],no_adoption=(
            t['pairs']==inset['rows']==bucket['pairs']<=anchor['anchored']==inputs['fg']<=t['exact']==bucket['exact']
            and not (inputs['both'] or inputs['bg'] or t['begins'] or t['sent'] or t['rows'] or t['pixels']
            or t['first'] or t['reuse'] or t['audited'] or anchor['submitted'] or anchor['hits']
            or inset['jobs'] or inset['hits'] or bucket['jobs'] or bucket['hits'])))
    except ValueError as e:
        data['anchor80']=dict(error=str(e))
    if ver in ('z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        try:
            data['idle80']=record(lines,'manet-z80: ','recognizers headers controllers views query layout')
            if ver in ('z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                from manet_cc_latency import first_pan
                data['first81']=first_pan(lines,data)
                if ver in ('z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                    from manet_cc_latency import preparation83
                    data['prep83']=preparation83(lines,data['first81'])
                    if ver in ('z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                        from manet_cc_latency import peak_ranges84
                        data['ranges84']=peak_ranges84(lines,data)
                        if ver in ('z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                            from manet_cc_latency import children85
                            data['children85']=children85(lines,data)
                            if ver in ('z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                                from manet_cc_latency import focus86
                                data['focus86']=focus86(lines,data)
                                if ver in ('z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                                    from manet_cc_latency import focus87
                                    data['focus87']=focus87(lines,data)
                                    if ver in ('z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                                        from manet_cc_latency import focus88
                                        data['focus88']=focus88(lines,data)
                                        if ver in ('z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                                            from manet_cc_latency import focus89
                                            data['focus89']=focus89(lines,data)
                                            if ver in ('z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                                                from manet_cc_latency import focus90
                                                data['focus90']=focus90(lines,data,coordinates=ver in ('z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'))
                                                if ver in ('z102','z103','z104','z105','z106','z107','z108','z109'):
                                                    from manet_z102_trace import coverage,projection103
                                                    data['coverage102']=coverage(lines,data['focus90'])
                                                    if ver in ('z103','z104','z105','z106','z107','z108','z109'):
                                                        data['projection103']=projection103(lines,data['coverage102'])
                                                if ver in ('z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                                                    from manet_cc_latency import focus91
                                                    data['focus91']=focus91(lines,data)
                                                    if ver in ('z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                                                        from manet_cc_latency import focus92
                                                        data['focus92']=focus92(lines,data)
                                                        if ver in ('z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                                                            from manet_cc_latency import focus93
                                                            data['focus93']=focus93(lines)
                                                            if ver in ('z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                                                                from manet_cc_latency import focus94
                                                                data['focus94']=focus94(lines)
                                                                if ver in ('z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                                                                    from manet_cc_latency import focus95
                                                                    data['focus95']=focus95(lines)
            for i in range(4,31 if ver in ('z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109') else 22 if ver=='z83' else 15 if ver in ('z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109') else 11):
                data['ops79'][i]=record(lines,f'manet-z79t: op={i} ','count first total peak')
        except ValueError as e:
            data['checks79'].append(str(e))
    h=data.get('timing',{}).get('phases',{}).get(8,{}).get('held')
    if not h or not data.get('moves59'):return
    move=data['moves59'][0][-1]
    a,b=h['start_us'],h['stop_us']
    rows=[r for r in data['timing']['rows'] if r['fence'] and move<=r['begin']<=r['end']<b]
    ops=data.get('ops79',{})
    actual=ops.get(0,{})
    which='pan'
    if not actual.get('first') and ops.get(10,{}).get('first'):
        which='will_present'
        actual=ops[10]
    if rows:
        data['after_move80']=[dict(frame=r['frame'],begin=r['begin']-a,end=r['end']-a,render=r['render'])
                              for r in rows[:3]]
    if actual.get('first'):
        start=actual['first']
        e=next((ev for ev in data['first78'][8]['slow'] if ev['at']<=start-a<ev['at']+ev['wall']),None)
        if e:
            ts=a+e['at']+e['wall']
            after=next((r for r in rows if r['begin']>=ts),None)
            data['pan80']=dict(event=e,marker=which,first=start-a,end=ts-a,
                next_begin=after['begin']-a if after else None,next_write=after['end']-a if after else None)

def review(ver):
    interval=236 if ver in ('z45','z46','z47','z48','z49','z50','z51','z52','z53','z54','z55','z56','z57','z58','z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109') else 301
    path=DIST/f'xnu-var53c37{ver}-auto-startup-ram2c-container-t{interval}.log'
    data=inspect(path)
    raw=path.read_bytes().decode('utf8','replace')
    data['gesture_evidence']=gesture_evidence(raw)
    text=primary(live_transcript(raw)[0])
    if ver in ('z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_z20e_compare import separate_d31
        text=separate_d31(text)
    if ver in ('z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):evidence78(data,text)
    if ver in ('z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):evidence79(data,text)
    if ver in ('z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):reuse82(data,text)
    if ver in ('z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        data['scaled77']={p:counters(text,f'manet-z77: p={p} ') for p in (4,6,8)}
    if ver in ('z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        data['current76']={p:counters(text,f'manet-z76g: p={p} ') for p in (4,6,8)}
        data['spans76']={p:counters(text,f'manet-z76: p={p} ') for p in (4,6,8)}
        data['history76']=counters(text,'manet-z76h: ')

    if ver in ('z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        if ver in ('z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
            plane_lines='\n'.join(line for line in text.splitlines() if 'manet-z72: candidates=' in line)
            data['plane72']=counters(plane_lines,'manet-z72: ')
            data['rejections72']=re.findall(r'manet-z72: (input|gate)=(\d+) n=(\d+)',text)
        data['pressure71']=re.findall(r'manet-z71: pressure kind=(\d+) n=(\d+) request=(\d+) local=(\d+) global=(\d+) slots=(\d+)',raw.split('== PANIC:',1)[0])
        if ver in ('z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
            from manet_z73_evidence import projection
            data['uv73']=projection(text)
        if ver in ('z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
            data['tile74']=counters(text,'manet-z74: ')
        if ver in ('z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
            data['actual75']=counters(text,'manet-z75: ')
        data['pair70']=counters(text,'manet-z70: pair ')
        bindings=set(re.findall(r'manet-z70: bind=(-?\d+) registered=([01])',raw))
        data['binding70']=[list(map(int,v)) for v in sorted(bindings)]
        data['display72']={}
        for key in ('manet-z41: trials=', 'manet-z52: area=', 'manet-ca23: sent=', 'manet-c30: CA23 k submitted='):
            tag=key.rsplit(' ',1)[0]+' '
            lines='\n'.join(l for l in text.splitlines() if key in l)
            data['display72'][key]=counters(lines,tag)
    if ver in ('z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_z68_evidence import native
        data['native68']=native(text)
    if ver in ('z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_z64_evidence import evidence
        data['evidence64']=evidence(text)
    if ver in ('z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_z66_evidence import discovery
        data['discovery66']=discovery(text)
        if not data.get('timing',{}).get('rows'):
            if ver in ('z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109') and data.get('timing',{}).get('reason')=='unchecked swaps':
                # Preserve the full-window rejection. Count only driver-acknowledged writes.
                from manet_z20e_compare import measure
                from manet_z20_timing import interval_rows
                trace=[]
                measure(text,trace=trace)
                writes=[r for r,_ in trace if r['m']==1]
                extra=[r for r,_ in trace if r['m'] not in (1,2)]
                if (trace and writes and extra==[trace[0][0]] and trace[0][1]['p']==2 and
                    not extra[0]['e'] and not extra[0]['n'] and not data['invalid'] and
                    not data['failures'] and not data['bad'] and data['retained']['unconfirmed']==1 and
                    all(r['n']==i and r['e']==0x3800+i and r['s'] and not r['bad'] and not r['err']
                        for i,r in enumerate(writes,2)) and
                    all(r['s'] and r['l']==1 and not any(r[k] for k in 'n e px c g w b v d r bad err'.split())
                        for r,_ in trace if r['m']==2) and
                    data['retired']==[(str(writes[-1]['n']),str(writes[-1]['e']),str(writes[-1]['s']),'1')] and
                    re.findall(r'manet-c30: stopV completed=(\d+) head=\d+ safe=(\d+)',text)==[(str(writes[-1]['n']),'1')]):
                    data['confirmed_only']=dict(unchecked=extra[0]['f'],verified=False,
                        phases=interval_rows(text,trace)['phases'],writes=len(writes))
                    if ver in ('z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
                        # Keep partial measurements separate. Never promote a
                        # trace with an unchecked swap to verified timing.
                        from manet_z60_pacing import pacing
                        timing=interval_rows(text,trace)
                        diag=dict(data,timing=timing)
                        diag['moves59']=[tuple(map(int,r)) for r in re.findall(
                            r'manet-z59: move=(\d+) posted=(\d+) read=(\d+) start=(\d+) end=(\d+)',text)]
                        diag['pacing60']=pacing(text,timing['phases'][8],None,ring=True)
                        if 'retained' in diag['pacing60']:
                            diagnostics80(diag,text,ver)
                            partial=data['confirmed_only']
                            partial['rows']=timing['rows']
                            partial['move_window78']=move_window78(diag)
                            for field in ('first81','pan80','after_move80','idle80','anchor80','prep83','ranges84','children85','focus86','focus87','focus88','focus89','focus90','focus91','focus92','focus93','focus94','focus95','coverage102','projection103'):
                                if field in diag:partial[field]=diag[field]
                        else:
                            data['checks79'].append('missing event ring')
            data['errors'].append('missing verified gesture timing')
            sent=[row for row in text.splitlines() if row.startswith('manet-ca23: sent=')]
            if ver in ('z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):diagnose76(data,text)
            data['capture']={'sent':counters(sent[0],'manet-ca23: ') if len(sent)==1 else None}
            data['presenter_records']=[line for line in text.splitlines() if
                line.startswith(('manet-z16u: status=', 'manet-z16k: retired=',
                                 'manet-c30: auto37 stop=', 'manet-c30: stopV completed=',
                                 'manet-z16f1: probe ', 'manet-z40: installed='))]
            print(ver,data['errors'],data['discovery66'],data['presenter_records'])
            return data
    if ver in ('z47','z49','z50','z51','z52','z53','z54','z55','z56','z57','z58','z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109') and data.get('timing',{}).get('reason')=='unchecked swaps':
        from manet_z20e_compare import measure
        from manet_z20_timing import interval_rows
        trace=[]
        measure(text,trace=trace)
        unknown=[(r['f'],s['p']) for r,s in trace if r['m'] not in (1,2)]
        if len(unknown)==1 and unknown[0][1]==2 and trace[0][0]['f']==unknown[0][0]:
            data['phase8_diagnostic']={'verified':False,'unchecked':unknown,
                                       'phase':interval_rows(text,trace)['phases'][8]}
    stats={'full_reserve':4} if ver in ('z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109') else {}
    for prefix,key in [('manet-z40: ','installed'),('manet-z40: ','intervals'),('manet-z39: ','sources'),('manet-z38: ','zero'),('manet-z38: ','proj'),('manet-z36: ','mixed'),('manet-z36: ','found'),('manet-z34: ','flush'),('manet-z33: ','sparse'),('manet-z32: ','lookups'),('manet-z31: ','query'),('manet-z31: ','sid'),('manet-c30: CA23 k ','submitted'),('manet-z30: ','rows'),('manet-z29clip: ','seen'),('manet-z28: ','fg'),('manet-z28: ','anchored'),('manet-z26: ','begin'),('manet-z26: ','blends'),('manet-z26: bucket ','samples'),
                       ('manet-ca24: ','begins'),('manet-ca23: ','sent'),('manet-ca23: ','image_calls')]:
        entries=[line for line in text.splitlines() if prefix+key+'=' in line]
        stats[key]=counters(entries[0],prefix) if len(entries)==1 else None
    if ver in ('z37','z38','z39','z40','z41','z42','z43','z44','z45','z46','z47','z48','z49','z50','z51','z52','z53','z54','z55','z56','z57','z58','z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        for key in ('seen','matched'):
            lines=[line for line in text.splitlines() if 'manet-z37: '+key+'=' in line]
            stats['trace_'+key]=counters(lines[0],'manet-z37: ') if len(lines)==1 else None
    lines=[line for line in text.splitlines() if 'manet-z41: trials=' in line]
    if len(lines)==1:stats['trials']=counters(lines[0],'manet-z41: ')
    if 'manet-z42: surface=' in text:
        drops=counters(text,'manet-z42: ')
        stats['guards']=drops
        if drops and stats.get('trials'):
            trial=stats['trials']
            stats['guard_balance']=(
                sum(drops[k] for k in 'surface source stride address rowMismatch dimensions format capacity'.split())+trial['valid']==trial['geometry']
                and sum(drops[k] for k in 'group window pending touch target alias budget result'.split())==trial['skipped'])
    if 'manet-z44: s0=' in text:
        stats['samplers']=counters(text,'manet-z44: ')
    if 'manet-z46: tables=' in text:stats['nearest']=counters(text,'manet-z46: ')
    if 'manet-z47: plain=' in text:stats['direct47']=counters(text,'manet-z47: ')
    if 'manet-z48: saved=' in text:stats['spans48']=counters(text,'manet-z48: ')
    if 'manet-z49: first=' in text:stats['chain49']=counters(text,'manet-z49: ')
    if 'manet-z50: published=' in text:
        scope=stats['scope50']=counters(text,'manet-z50: ')
        if scope and stats.get('spans48') and stats.get('chain49'):
            stats['scope_balance']=(
                scope['desktop']<=scope['blocks']<=scope['published']
                and scope['remote']<=scope['attributed']<=stats['spans48']['hits']
                and scope['direct']+scope['temp']<=scope['attributed']
                and 96*scope['direct']<=scope['pixels']<=(256 if 'manet-z51: rows=' in text else 255)*scope['direct']
                and scope['attributed']-scope['temp']==stats['chain49']['tasks'])
    if ver in ('z52','z53','z54','z55','z56','z57','z58','z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):stats['rect52']=counters(text,'manet-z52: ')
    if ver in ('z53','z54','z55','z56','z57','z58','z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        for key,field in [('operands','multi='),('operand_calls','multiCalls=')]:
            lines=[line for line in text.splitlines() if 'manet-z53: '+field in line]
            if len(lines)==1:stats[key]=counters(lines[0],'manet-z53: ')
    if 'manet-z55: opened=' in text:
        from manet_z55_timing import correlate
        data['timeline55']=correlate(text,stats['sent'],data['timing'])
        if ver in ('z104','z105','z106','z107','z108','z109'):
            from manet_z104_audit import audit
            data['recovery104']=audit(text.splitlines(),data['timeline55'])
    if ver in ('z56','z57','z58','z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_z56_clock import windows
        data['clock56']=windows(text,data['timing'])
    if ver=='z57':
        records=[]
        for key in ['candidates=', 'desktop=0 ', 'desktop=1 ']:
            lines=[line for line in text.splitlines() if 'manet-z57: '+key in line]
            if len(lines)!=1:raise ValueError('missing or duplicate z57 '+key)
            records.append(counters(lines[0],'manet-z57: '))
        sampler,off,desktop=records
        stats['sample57']=sampler
        stats['workers57']=[off,desktop]
        stats['balance57']=(not sampler['bad'] and
            32*sampler['rows']<=sampler['pixels']<=828*sampler['rows'] and
            (not sampler['rows'] or sampler['checked']>=32) and
            all(b['elapsed']==b['lead']+b['body']+b['tail'] and
                max(b['slow'],b['observed'])<=b['calls'] for b in [off,desktop]))
    if ver in ('z58','z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_z58_cost import profile
        stats['cost58']=profile(text)
    if ver in ('z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        for name,tag in [('matrix59','trials'),('chain59','sampled')]:
            records=[line for line in text.splitlines() if 'manet-z59: '+tag+'=' in line]
            if len(records)!=1:raise ValueError('missing or duplicate '+tag)
            stats[name]=counters(records[0],'manet-z59: ')
        a,b=stats['matrix59'],stats['chain59']
        stats['balanced59']=(a['bad']==0 and a['hits']+a['audits']<=a['trials'] and
            96*a['hits']<=a['pixels']<=256*a['hits'] and b['argb']+b['mask']+b['half']==b['full']
            and b['full']<=b['pair']<=b['sampled'] and 96*b['full']<=b['area']<=828*b['full'])
        moves=[tuple(map(int,r)) for r in re.findall(r'manet-z59: move=(\d+) posted=(\d+) read=(\d+) start=(\d+) end=(\d+)',text)]
        data['moves59']=moves
        if moves and all(i==j and p<=r<=s<=e for j,(i,p,r,s,e) in enumerate(moves)):
            phase=data['timing'].get('phases',{})
            clock=data['clock56']
            if not phase and 'phase8_diagnostic' in data:
                diagnostic=interval_rows(text,trace)
                phase=diagnostic['phases']
                clock=windows(text,diagnostic)
                data['phase8_diagnostic']['clock']=clock.get(8)
            down=phase.get(8,phase.get('8',{})).get('held',{}).get('start_us')
            if down:
                data['move_times59']=dict(first_post=moves[0][1]-down,first_end=moves[0][4]-down,
                    worst=max(e-p for i,p,r,s,e in moves),count=len(moves))
                for gap in clock.get(8,{}).get('gaps',[]):
                    first=down+gap['offset']
                    gap['delivered']=sum(first<=e<first+gap['gap'] for i,p,r,s,e in moves)
    if ver in ('z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_z60_pacing import pacing
        phase8=data.get('phase8_diagnostic',{})
        data['pacing60']=pacing(text,data['timing'].get('phases',{}).get(8,phase8.get('phase')),
                                data['clock56'].get(8,phase8.get('clock')),ring=ver in ('z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'))
    if ver in ('z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        from manet_z62_cost import filter_counts, thread_cost, drag
        data['drag62']=drag(text,data)
        if ver=='z62':
            data['sampler62']=filter_counts(text)
        if ver in ('z63r','z63'):
            from manet_z62_cost import blend_counts
            data['blend63']=blend_counts(text)
        if ver in ('z62','z63r','z63'):
            data['thread62']=thread_cost(text,data['pacing60'],data['timing'].get('phases',{}).get(8))
            if 'phase8_diagnostic' in data:
                # Keep the full-run rejection. Check the drag independently
                # and distinguish duplicate submissions from fresh writes.
                segment=data['phase8_diagnostic']
                subset=[r for r,s in trace if s['p']==8]
                writes=[r for r in subset if r['m']==1]
                copies=[r for r in subset if r['m']==2]
                contiguous=bool(writes) and all(
                    r['n']==writes[0]['n']+i and r['e']==0x3800+r['n']
                    and r['s'] and not r['bad'] and not r['err'] for i,r in enumerate(writes))
                unchanged=all(r['s'] and r['l']==1 and not any(
                    r[k] for k in 'n e px c g w b v d r bad err'.split()) for r in copies)
                segment['drag_records']=dict(writes=len(writes),duplicates=len(copies),
                    continuous_fences=bool(contiguous),duplicate_fields_ok=unchanged,
                    complete=len(subset)==len(writes)+len(copies))
                segment['thread62']=thread_cost(text,data['pacing60'],segment['phase'])
                segment['rows']=[r for r in interval_rows(text,trace)['rows'] if r['phase']==8]
    if ver in ('z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):data['move_window78']=move_window78(data)
    if ver in ('z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):diagnostics80(data,text,ver)
    layers=data.get('layers_'+ver,{})
    if ver in ('z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        if ver in ('z101','z102','z103','z104','z105','z106','z107','z108','z109') and 'trace101' not in layers:
            data['errors'].append('missing intermediate attempt trace')
        if layers.get('intermediate100') and 'intermediate layer integrity' not in layers.get('errors',[]):
            stats['intermediate100']=layers['intermediate100']
        else:data['errors'].append('missing verified intermediate layer counters')
    if layers.get('two_row') and not layers.get('errors'):stats['two_row']=layers['two_row']
    if ver in ('z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109') and all(data['current76'].values()):stats['current76']=data['current76']
    if ver in ('z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):diagnose76(data,text)
    data['capture']=stats
    data['draws']=[line.split('manet-z40: ')[1] for line in text.splitlines() if 'manet-z40: draw=' in line]
    if stats.get('installed'):
        from manet_z40_geometry import geometry
        data['geometry']=geometry(data['draws'])
    if ver in ('z32','z33','z34','z35','z36','z37','z38','z39','z40','z41','z42','z43','z44','z45','z46','z47','z48','z49','z50','z51','z52','z53','z54','z55','z56','z57','z58','z59','z60','z61','z62','z63r','z63','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109'):
        data['target_accounting']=verify_target(stats)
    down=data.get('timing',{}).get('phases',{}).get(8,{})
    if not down:down=data.get('timing',{}).get('phases',{}).get('8',{})
    print(ver,data['errors'],data.get('snapshot'),data.get('retired'),down)
    print(stats)
    return data

if __name__=='__main__':
    import sys
    last=sys.argv[1] if len(sys.argv)>1 else 'z80'
    assert last in ('z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109')
    versions=('z61','z64','z65','z66','z67','z68','z69','z70','z71','z72','z72b','z73','z74','z75','z75b','z76','z77','z78','z79','z80','z80b','z81','z82','z83','z84','z85','z85b','z86','z87','z88','z89','z90','z91','z92','z93','z94','z95','z96','z97','z98','z99','z100','z101','z102','z103','z104','z105','z106','z107','z108','z109')
    results={v:review(v) for v in versions[:versions.index(last)+1] if (v!='z85' or last=='z85' or (DIST/'xnu-var53c37z85-auto-startup-ram2c-container-t236.log').is_file()) and (v!='z80b' or last=='z80b' or (DIST/'xnu-var53c37z80b-auto-startup-ram2c-container-t236.log').is_file()) and (v!='z80' or last=='z80' or (DIST/'xnu-var53c37z80-auto-startup-ram2c-container-t236.log').is_file()) and (v!='z75' or last=='z75' or (DIST/'xnu-var53c37z75-auto-startup-ram2c-container-t236.log').is_file())}
    (DIST/(last+'-comparison.json')).write_text(json.dumps(results,indent=2),encoding='utf8')
