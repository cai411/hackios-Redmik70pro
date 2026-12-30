"""Audit z16b against z16's unchanged functional and display-cadence gates.

Only the primary log supplies swaps and CPU intervals. IRQ samples, display
thread identity and cache metadata can survive only in the kernel replay.
Their multiplicity is not evidence of additional work.
"""
import argparse
from bisect import bisect_left
from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
from struct import error as StructError

from manet_sigbus import Cache, DEFAULT_DIR, cache_symbols
from manet_var53c37z16_log import BASE, DIST, check as z16, frames, primary, stats


Z16A = '594933bfbcad08b46862735ec3bf8568ffb05c84aa2dec11698d264d463a57d5'
PHASES = {'down_drag': (8,), 'down_release': (9,), 'down': (8, 9)}
HEX = r'(?:0x)?[a-fA-F0-9]+'
OWNER = re.compile(r'manet-c30: ownerT tid=(\d+) end=1 kernel=(\d+) proc=(\S+) name=([^\s]*)')
CACHE = re.compile(rf'manet-c30: cacheT base=({HEX}) slide=({HEX})\b')
SAMPLE = re.compile(rf'manet-c30: pcT ([89]) (\d+) (\d+) ({HEX}) ({HEX})\b')
END = re.compile(
    r'manet-c30: endR id=\d+ tid=\d+ same=\d+ gap=\d+ runnable=\d+ cpu=\d+ '
    r'usr=\d+ core=\d+ wait=\d+ from=\d+ hint=\d+ irq=\d+ result=\d+ precise=\d+\b')


def owner(text):
    rows = set(OWNER.findall(text))
    if len(rows) != 1:
        raise ValueError('missing or conflicting SwapEnd owner')
    tid, kernel, proc, name = rows.pop()
    if (kernel, proc, name) != ('0', 'backboardd', 'com.apple.coreanimation.display.primary') or not int(tid):
        raise ValueError('SwapEnd owner is not backboardd display.primary')
    return int(tid)


def intervals(text, records):
    """Consecutive same-thread SwapEnd snapshots, distinct from display dt."""
    try:
        tid = owner(text)
    except ValueError:
        tid = None
    ends = {}
    for line in END.findall(primary(text)):
        r = {k: int(v) for k, v in re.findall(r'(\w+)=(\d+)', line)}
        if ends.setdefault(r['id'], r) != r:
            ends[r['id']] = None
    rows = []
    for n, f in sorted(records.items()):
        if f['p'] not in (8, 9):
            continue
        prev = records.get(n - 1)
        row = dict(frame=n, phase=f['p'], dt=f['dt'], gap=f['gap'], draw=f['total'])
        rows.append(row)
        if not prev or not (0 < f['begin'] <= f['end'] <= f['done'] and prev['end'] < f['end']):
            row['missing'] = 'no consecutive swap'
            continue
        row.update(until_begin=max(0, f['begin'] - prev['done']),
                   swap=max(0, f['end'] - max(prev['done'], f['begin'])))
        r = ends.get(f['id'])
        # The kernel only prints endR for intervals of at least 24 ms.
        # Missing counters never turn into zero-cost frames.
        if not r or not (r['tid'] == tid and r['same'] == r['precise'] == 1):
            row['missing'] = 'no precise same-thread endR'
            continue
        if not (0 <= r['usr'] <= r['cpu'] <= r['runnable'] <= r['gap']):
            row['missing'] = 'inconsistent thread counters'
            continue
        row.update(tid=tid, core=r['core'], end_gap=r['gap'], cpu=r['cpu'], user=r['usr'],
                   kernel=r['cpu'] - r['usr'], runnable_wait=r['runnable'] - r['cpu'],
                   off=r['gap'] - r['runnable'], longest_wait=r['wait'],
                   source=r['from'], irq=r['irq'],
                   end_gap_error=abs(r['gap'] - (f['end'] - prev['end'])))
    return rows


def summarize(rows):
    def group(items):
        measured = [r for r in items if 'cpu' in r]
        fields = ('end_gap', 'cpu', 'user', 'kernel', 'runnable_wait', 'off')
        totals = {k: sum(r[k] for r in measured) for k in fields}
        elapsed = sum(r['dt'] for r in items)
        return dict(frames=len(items), elapsed_us=elapsed,
                    fps=round(len(items)*1e6/elapsed, 3) if elapsed else None,
                    dt_us=stats(r['dt'] for r in items),
                    measured=len(measured), missing=len(items)-len(measured),
                    end_totals_us=totals,
                    end_fractions={k: totals[k]/totals['end_gap'] if totals['end_gap'] else None
                                   for k in fields[1:]},
                    end_us={k: stats(r[k] for r in measured) for k in fields + ('end_gap_error',)},
                    cpu_over_50ms=sum(r['cpu'] > 50000 for r in measured))

    result = {}
    for name, phases in PHASES.items():
        subset = [r for r in rows if r['phase'] in phases]
        result[name] = dict(all=group(subset), slow=group([r for r in subset if r['dt'] > 50000]))
    return result


def references():
    combined, runs = [], {}
    for key, suffix, expected in [('z15b', s, pin) for s, pin in zip(('', 'a', 'b'), BASE)] + [
            ('z16a', '', Z16A)]:
        path = DIST / f'xnu-var53c37{key}-auto-startup-ram2c-container-t291{suffix}.log'
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f'reference changed: {path}')
        text = raw.decode('utf8', 'replace')
        rows = intervals(text, frames(text))
        runs[key + ('-' + suffix if suffix else '')] = dict(
            log=path.name, sha256=expected, summary=summarize(rows))
        if key == 'z15b':
            combined.extend(rows)
    return dict(z15b_combined=summarize(combined), runs=runs)


def hotspots(samples):
    def tally(k):
        counts = Counter(x[k] for x in samples if x[k])
        return sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))

    return dict(samples=len(samples), resolved=sum(bool(x['pc']) for x in samples),
                functions=tally('pc'), callers=tally('caller'), images=tally('image'))


def profile(text, records, directory=DEFAULT_DIR):
    proof = dict(verified=False)
    try:
        tid = owner(text)
        proof['tid'] = tid
        caches = {(int(b, 16), int(s, 16)) for b, s in CACHE.findall(text)}
        if len(caches) != 1:
            raise ValueError('missing or conflicting shared cache base/slide')
        base, slide = caches.pop()
        proof.update(base=hex(base), slide=hex(slide))
        unique = {}
        total = 0
        for phase, thread, stamp, pc, lr in SAMPLE.findall(text):
            total += 1
            key = int(thread), int(stamp)
            sample = int(phase), int(pc, 16), int(lr, 16)
            if unique.setdefault(key, sample) != sample:
                raise ValueError('conflicting IRQ replay for the same thread and timestamp')
        proof.update(raw=total, unique=len(unique), duplicates=total-len(unique))
        if not unique:
            raise ValueError('no downward pcT samples')

        # Associate a sample with the first SwapEnd at or after the IRQ.
        # Never cross a frame gap or borrow evidence from the adjacent phase.
        ends = sorted((r['end'], n) for n, r in records.items())
        times = [end for end, _ in ends]
        joined = []
        rejected = Counter()
        for (thread, stamp), (phase, pc, lr) in sorted(unique.items()):
            i = bisect_left(times, stamp)
            if thread != tid:
                rejected['other_thread'] += 1
            elif not i or i == len(ends) or ends[i-1][1]+1 != ends[i][1]:
                rejected['outside_consecutive_ends'] += 1
            else:
                n = ends[i][1]
                f = records[n]
                if f['p'] != phase or not 0 < f['begin'] <= f['end'] <= f['done']:
                    rejected['unmatched_swap'] += 1
                    continue
                joined.append((phase, n, stamp, stamp >= f['begin'], pc, lr))
        proof.update(joined=len(joined), rejected=dict(rejected))
        if not joined:
            raise ValueError('no display.primary IRQs matched downward swaps')

        # Cache verifies all subcache UUIDs. cache_symbols checks the local
        # .symbols UUID before resolving addresses at actual function starts.
        cache = Cache(Path(directory))
        if base - slide != cache.starts[0]:
            raise ValueError('cache base and slide do not match local mappings')
        proof['local_symbol_uuid'] = cache.symbol_uuid.hex()
        samples = []
        with cache_symbols(cache) as describe:
            @lru_cache(None)
            def lookup(addr):
                if addr <= 0 or addr % 4:
                    return None, None
                image = cache.resolve(addr)[2]
                if not image or ':' in image:
                    return None, None
                image = image.split('+')[0]
                # describe() returns only an image+offset if no symbol was
                # found. Such hits cannot by themselves verify a phase.
                symbol = describe(addr).partition(' ')[2].split('+0x')[0]
                return image, symbol or None

            for phase, n, stamp, inside, pc, lr in joined:
                image, name = lookup(pc - slide)
                _, caller = lookup(lr - slide - 4)
                samples.append(dict(phase=phase, frame=n, at_us=stamp, in_swap=inside,
                                    image=image, pc=name, caller=caller))
        groups = {}
        for name, phases in PHASES.items():
            rows = [r for r in samples if r['phase'] in phases]
            groups[name] = dict(all=hotspots(rows),
                                before_begin=hotspots([r for r in rows if not r['in_swap']]),
                                begin_to_end=hotspots([r for r in rows if r['in_swap']]))
        proof.update(groups=groups, samples=samples)
        if not all(groups[k]['all']['resolved'] for k in ('down_drag', 'down_release')):
            raise ValueError('need resolved display.primary PCs in both phases 8 and 9')
        proof['verified'] = True
    except (ValueError, OSError, StructError, IndexError, KeyError, TypeError) as exc:
        proof['error'] = str(exc)
    return proof


def blend_evidence(text):
    d = dict(verified=False, full_layer_tree=False)
    for key, pattern in (
        ('probe', r'compare=\d+ lib=\d+ vec=\d+ enabled=\d+'),
        ('gpu', r'rows=\d+ exact=\d+ diff=\d+ max=\d+ mixed=\d+'),
        ('user', r'eligible=\d+ neon=\d+ bad=\d+ sent=\d+ recv=\d+ exact=\d+ reject=\d+ hits=\d+')):
        matches = re.findall(r'manet-z16b: ' + pattern + r'\b', primary(text))
        if len(matches)!=1:
            d['error']='missing or duplicated '+key
            return d
        d[key]={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',matches[0])}
    p,g,u=d['probe'],d['gpu'],d['user']
    d['verified']=bool(0<u['recv']<=g['rows']<=u['sent']<=900 and
        u['sent']-u['recv']<=1 and u['exact']==u['recv'] and g['exact']==g['rows'] and
        g['rows']<=g['mixed']<=256*g['rows'] and not any((g['diff'],g['max'],u['bad'],u['reject'])) and
        u['eligible']>=u['neon']+u['hits']+u['sent'] and
        (not u['neon'] or (p['enabled']==1 and not p['compare'] and 0<p['vec']*10<p['lib']*9)))
    d['reused_gpu_pixels']=u['hits']*256 if d['verified'] else 0
    return d


def check(text, directory=DEFAULT_DIR):
    report = z16(text)
    records = frames(text)
    rows = intervals(text, records)
    proof = profile(text, records, directory)
    blend = blend_evidence(text)
    report.update(
        blend_z16b=blend,
        profile_z16b=proof,
        latency_z16b=dict(
            method=('Primary desk37 dt for every down frame, slow > 50 ms. CPU and waits use '
                    'precise same-thread endR intervals only, not the display gap. IRQ counts '
                    'are samples, not durations. All times are microseconds.'),
            rows=rows, summary=summarize(rows), references=references()),
        functional_z16b=bool(report['functional_z16'] and proof['verified'] and blend['verified']),
        verified_z16b=bool(report['verified_z16'] and proof['verified'] and blend['verified']))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    parser.add_argument('output', nargs='?', type=Path)
    parser.add_argument('--cache', type=Path, default=DEFAULT_DIR)
    args = parser.parse_args()
    raw = args.log.read_bytes()
    report = check(raw.decode('utf8', 'replace'), args.cache)
    report['log_sha256'] = hashlib.sha256(raw).hexdigest()
    if args.output:
        with args.output.open('x', encoding='utf8') as f:
            json.dump(report, f, indent=2)
            f.write('\n')
        for key in ('functional_z16', 'verified_z16', 'functional_z16b', 'verified_z16b'):
            print(key, report[key])
        p = report['profile_z16b']
        print('profile', p.get('error') or {k: v['all']['resolved'] for k, v in p['groups'].items()})
        for name in ('gestures', 'down'):
            print(name, report['display_cadence'][name])
        print('down slow CPU', report['latency_z16b']['summary']['down']['slow'])
    else:
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
