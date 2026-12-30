"""Report queue evidence independently from rendering and presentation."""
import re
from manet_var53c37z20a5_log import check as prior, primary, live_transcript


def counters(main):
    rows=re.findall(r'^manet-z26: ([^\r\n]+)',main,re.M)
    if len(rows)!=1:
        return {'stage':'missing or duplicate counters'}
    m=re.fullmatch(r'hook=(1) submits=(\d+) ib=(\d+) accesses=(\d+) manifest=([01]) '
                   r'complete=([01]) reasons=([0-9a-f]+) flags=([0-9a-f]+) waits=(\d+) signals=(\d+)',rows[0])
    if not m:
        return {'stage':'bad counters or unavailable hook'}
    names='hook submits ib accesses manifest complete reasons flags waits signals'.split()
    d={k:int(v,16 if k in ('flags','reasons') else 10) for k,v in zip(names,m.groups())}
    if not d['submits'] or not d['ib']:
        stage='no draw submission observed'
    elif d['flags']!=0x49:
        stage='unsupported kernel capabilities'
    elif d['waits']:
        stage='input sync unsupported'
    elif not d['manifest'] or not d['complete'] or d['reasons']:
        stage='incomplete resource manifest'
    elif d['ib']>32 or d['accesses']>160 or d['ib']+d['accesses']>168:
        stage='manifest exceeds wire bounds'
    else:
        stage='candidate only, needs hardware completion evidence'
    return dict(d,stage=stage)


def check(raw):
    result=prior(raw)
    result['queue_z20a6r1']=counters(primary(live_transcript(raw.decode('utf8','replace'))[0]))
    return result
