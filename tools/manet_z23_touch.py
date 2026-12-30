"""Report dispatch, DisplayLink and GPU events separately. Times in device us."""
import json
import re
import sys
from manet_z23_layers import DIST

LINK = re.compile(r'manet-z23w: link start=(\d+) down=(\d+) tick=(\d+) first=(\d+) last=(\d+) end=(\d+) n=(\d+) peak=(\d+) range=([01])')
ACTIONS = re.compile(r'manet-z23w: requests warm=(\d+) drag=(\d+) down=(\d+) move=(\d+) up=(\d+)')
HID = re.compile(r'manet-z16d: hid p=([2-9]) posted=(\d+) read=(\d+) start=(\d+) end=(\d+)')


def analyze(main, data):
    lines = main.splitlines()
    pairs = []
    for left, right in zip(lines, lines[1:]):
        link, actions = LINK.fullmatch(left), ACTIONS.fullmatch(right)
        if not link or not actions:
            continue
        a, down, tick, first, last, b, n, peak, use_range = map(int, link.groups())
        warm, drag, downs, moves, ups = map(int, actions.groups())
        if (downs == 1 and n and 0 < a <= down <= tick <= last <= b and
                a <= first <= tick and peak <= last-first and
                (n > 1 or first == last == tick)):
            pairs.append(dict(down=down, tick=tick, start=a, end=b, first=first,
                              last=last, callbacks=n, peak=peak, range_api=use_range,
                              moves=moves, ups=ups, warm=warm, drag=drag))
    timing = data.get('timing', {})
    result = dict(links=main.count('manet-z23w: link '), eligible_pairs=len(pairs),
                  timing_verified=bool(timing.get('rows')), phases={})
    if not result['timing_verified']:
        result['warning'] = timing.get('reason', 'missing timing')
        timing = data.get('diagnostic', {})
    events = [list(map(int, m.groups())) for s in lines if (m := HID.fullmatch(s))]
    if len(events) != main.count('manet-z16d: hid ') or [e[0] for e in events] != list(range(2, 10)):
        return result
    prev = 0
    for p, posted, read, start, end in events:
        if not prev < posted <= read <= start <= end:
            return result
        prev = end
    for d, u in zip(events[::2], events[1::2]):
        p, posted, read, start, end = d
        stop = u[1]
        phase = dict(hid_us=end-posted, window_us=stop-posted)
        result['phases'][p] = phase
        valid = [r for r in timing.get('rows', []) if r['phase'] == p and r['fence']
                 and end <= r['begin'] <= r['end'] < stop]
        if valid:
            row = valid[0]
            phase.update(first_frame=row['frame'], first_us=row['end']-posted,
                         wait_us=row['begin']-end, draw_to_done_us=row['end']-row['begin'])
        matches = [q for q in pairs if end <= q['down'] <= q['tick'] < stop]
        if len(matches) == 1:
            q = matches[0]
            phase.update(link=q, notify_us=q['down']-end, tick_us=q['tick']-q['down'])
            after = next((r for r in valid if r['begin'] >= q['tick']), None)
            if after:
                phase.update(after_tick_frame=after['frame'], after_tick_us=after['end']-posted)
    return result


def report(version):
    from manet_z20e_compare import inspect
    if version not in ('z20f', 'z22d', 'z23', 'z24'):
        raise ValueError(version)
    path, = DIST.glob(f'xnu-var53c37{version}-auto-startup-ram2c-container-t351*.log')
    data = inspect(path)
    return dict(data['touch'], source=path.name, sha256=data['sha256'])


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['z23'], ['z24']):
        raise SystemExit('expected z23 or z24')
    target = sys.argv[1] if len(sys.argv)>1 else 'z23'
    versions = ('z20f', 'z22d', 'z23') + (('z24',) if target=='z24' else ())
    reports = {name: report(name) for name in versions}
    (DIST / f'desktop-{target}-touch.json').write_text(json.dumps(reports, indent=2), encoding='utf8')
    print(json.dumps(reports[target]))
