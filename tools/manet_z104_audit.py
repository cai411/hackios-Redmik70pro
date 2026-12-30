"""Compare the recovery marker against the completed CA23 job timeline."""
from manet_z23_layers import record


def audit(lines, timeline):
    marker=record(lines,'manet-z104: ','slow first delay early down blocked stops')
    if timeline['errors']:raise ValueError('invalid queue trace')
    jobs=timeline['jobs']
    if [j['job'] for j in jobs]!=list(range(1,len(jobs)+1)):
        raise ValueError('missing queue item')
    slow=[j for j in jobs if j['us']>8000 and (j['w'],j['h'])!=(828,1792)]
    if len(slow)!=marker['stops']:
        raise ValueError('slow submission count')
    def batch(j):
        return j['w']==256 and j['h']==128 and j['queue']>0
    rows=[j for j in jobs if batch(j)]
    expected=slow[0]['job'] if slow and batch(slow[0]) else 0
    if marker['slow']!=expected:raise ValueError('unverified slow job')
    later=[j for j in rows if expected and j['job']>expected]
    if (len(later)!=marker['early']+marker['down'] or
            sum(j['g']==1 for j in later)!=marker['early'] or
            (later[0]['job'] if later else 0)!=marker['first']):
        raise ValueError('resumed batch counts')
    if later:
        if not 120000<=marker['delay']<=later[0]['prep']-slow[0]['end']:
            raise ValueError('premature restart')
        if len(slow)>1 and later[-1]['job']>slow[1]['job']:
            raise ValueError('ignored second slow completion')
    elif marker['delay']:
        raise ValueError('delay without restart')
    return dict(marker,batches=len(rows),durations=[j['us'] for j in slow])
