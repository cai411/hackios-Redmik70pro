"""Report the effective preference, observed targets and shader probes separately."""
import re


def evidence(text):
    rows = [line.removeprefix('manet-z64: ') for line in text.splitlines()
            if line.startswith('manet-z64: ')]
    prefs = {p: [] for p in ('bb', 'sb')}
    startup = {p: [] for p in ('bb', 'sb')}
    for p, uid, installed, initial, managed in re.findall(
            r'^manet-z65: proc=(bb|sb) uid=(\d+) installed=(-1|0|1) initial=(-3|-2|-1|0|1) managed=([01])\r?$',
            text, re.M):
        startup[p].append(dict(uid=int(uid), file_deep=int(installed),
                               startup_deep=int(initial), forced=bool(int(managed))))
    targets, swaps, problems = [], [], []
    stages = {name: [] for name in ('native', 'bridge')}
    for row in rows:
        m = re.fullmatch(r'proc=(bb|sb) deep=(-?[012]) forced=([01])', row)
        if m:
            prefs[m[1]].append(dict(deep=int(m[2]), forced=bool(int(m[3]))))
            continue
        m = re.fullmatch(r'swTarget=(\d+) resolved=([01]) format=([0-9a-fA-F]{8})', row)
        if m:
            targets.append(dict(id=int(m[1]), resolved=bool(int(m[2])), fourcc=m[3].lower()))
            continue
        m = re.fullmatch(r'swap=(\d+) BGRA=(\d+) b3a8=(\d+) other=(\d+) last=([0-9a-fA-F]{8})', row)
        if m:
            total, bgra, deep, other = map(int, m.groups()[:4])
            if total != bgra + deep + other:
                problems.append('inconsistent swap counts')
            swaps.append(dict(total=total, BGRA=bgra, b3a8=deep, other=other, last=m[5]))
            continue
        m = re.fullmatch(r'route=(native|bridge) (.+)', row)
        if m:
            stages[m[1]].append(m[2])
        else:
            problems.append('unparsed probe row')
    if len(swaps) > 1 or len(targets) > 8 or len(set(t['id'] for t in targets)) != len(targets):
        problems.append('duplicate or oversized report')
    pipelines = {}
    for route, records in stages.items():
        starts = [r for r in records if r.startswith('device=')]
        results = [r for r in records if not r.startswith('device=')]
        # A created device/queue, shader selector or setup message is insufficient.
        created = None
        if len(starts) == len(results) == 1:
            if re.match(r'library=1 image_rect_blit_lpf vs=1 fs=1 format=80 pipeline=1 code=0 ', results[0]):
                created = True
            elif re.match(r'library=0 |library=1 image_rect_blit_lpf .* pipeline=0 |exception=', results[0]):
                created = False
        pipelines[route] = dict(created=created, records=records)
    return dict(preferences=prefs, startup=startup, sampled_sw_targets=targets, swaps=swaps, pipelines=pipelines,
                system_device=re.findall(r'^manet-z6: device=(\d+) class=(\S+)', text, re.M),
                queue=re.findall(r'^manet-z9: queue=(\S+) same=(\d+)', text, re.M),
                issues=problems)
