"""Cross-check complete source-over rectangles against upstream writes."""

def coverage(lines, upstream):
    from manet_z23_layers import record
    phases={}
    for p in ('4','6','8'):
        a=record(lines,f'manet-z102: p={p} ','jobs joined rect all_gpu used mixed short unhandled irregular')
        best=record(lines,f'manet-z102b: p={p} ','task draw x y w h pixels blend')
        u=upstream[p]
        area=best['w']*best['h']
        if not (a['jobs']==u['jobs']==a['joined']+a['unhandled']
                and a['rect']+a['irregular']==a['joined'] and a['all_gpu']<=a['rect']
                and a['rect']<=a['mixed']<=min(a['used'],u['mixed'])
                and a['short']<=a['used']<=u['applied']
                and best['x']+best['w']<=828 and best['y']+best['h']<=1792
                and best['blend']<=a['mixed']<=best['blend']*a['rect']
                and best['blend']<=best['pixels']<=min(a['used'],area)
                and (not a['rect'] or (a['all_gpu']<a['rect'] or best['pixels']==area))
                and (not a['rect'] or (a['all_gpu'] or best['pixels']<area))
                and (a['rect']!=1 or (a['used']==best['pixels'] and a['mixed']==best['blend']))
                and (all(best[k] for k in ('task','draw','blend')) if a['rect']
                     else not any(best.values()) and not a['used'])):
            raise ValueError('invalid polygon coverage phase '+p)
        phases[p]=dict(a,best=best)
    return phases


def projection103(lines, phases):
    from manet_z23_layers import record
    info=record(lines,'manet-z103c: ','batches rows reuse')
    if not (info['batches']<=info['rows'] and bool(info['batches'])==bool(info['rows'])):
        raise ValueError('copy worker counts')
    for p in '468':
        a=record(lines,f'manet-z103: p={p} ','joined shift clip shape x y missing translated')
        r=phases[p]
        if not (a['joined']==r['joined'] and max(a['shift'],a['clip'])<=r['joined']
                and a['translated']<=min(r['rect'],a['shift']+a['clip'])
                and max(a['shape'],a['x'],a['y'],a['missing'])<=r['irregular']
                and r['irregular']<=a['shape']+a['x']+a['y']+a['missing']):
            raise ValueError('projection counts '+p)
        info[p]=a
    return info
