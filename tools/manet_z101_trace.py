"""Validate joined 828-wide layer records independently from GPU job counts."""
import re

AREA = 828 * 1792
REASONS = ('applied', 'direct', 'empty', 'range', 'row_lock', 'alias_or_scratch',
           'row_limit', 'duplicate', 'disabled', 'partial', 'released', 'changed',
           'window_closed', 'quota', 'pending', 'begin', 'fence', 'changed_after')


def attempts(lines, layer):
    def records(prefix, fields, count):
        keys = fields.split()
        pattern = ' '.join(k + r'=(\d{1,20})' for k in keys)
        rows = []
        for line in lines:
            if line.startswith(prefix):
                match = re.fullmatch(pattern, line[len(prefix):])
                if not match:
                    raise ValueError(prefix + 'malformed')
                rows.append(dict(zip(keys, map(int, match.groups()), strict=True)))
        if len(rows) != count:
            raise ValueError(prefix + 'missing or duplicate record')
        return rows

    n = layer['armed']
    direct = records('manet-z101: ', 'direct', 1)[0]['direct']
    spans = records('manet-z101r: ', 'i task poly reason covered overlap clear opaque blank other external', n)
    times = records('manet-z101t: ', 'i start join held issue replay elapsed', n)
    for i, (s, t) in enumerate(zip(spans, times, strict=True)):
        code = s['reason']
        resolved = sum(s[k] for k in ('clear','opaque','blank','other'))
        pending = s['covered'] - resolved
        if not (s['i'] == t['i'] == i and s['task'] and s['poly'] and code < len(REASONS)
                and s['covered'] <= AREA and max(s['overlap'], s['external']) <= pending
                and t['join'] + t['issue'] + t['replay'] <= t['elapsed']
                and (code != 0 or (s['covered'] == AREA and s['overlap'] and not t['replay']))
                and (code != 1 or (resolved == AREA and not t['issue'] and not t['replay']))
                and (code != 2 or not s['covered'])
                and (code != 10 or (s['overlap'] and t['held'] != 4))):
            raise ValueError('invalid intermediate attempt ' + str(i))
        s.update(t, outcome=REASONS[code], deferred=pending)
    if not (direct == sum(a['reason'] == 1 for a in spans)
            and layer['empty'] == sum(a['reason'] == 2 for a in spans)
            and layer['peak'] == max((a['covered'] for a in spans), default=0)
            and layer['applied'] == sum(a['reason'] == 0 for a in spans)
            and layer['submitted'] == sum(a['reason'] in (0,16,17) for a in spans)
            and layer['mixed'] == sum(a['overlap'] for a in spans if a['reason'] == 0)
            and (layer['stale'] or layer['replay'] == sum(a['deferred'] for a in spans if a['reason'] >= 3))):
        raise ValueError('intermediate attempt totals')
    return dict(direct=direct, attempts=spans)
