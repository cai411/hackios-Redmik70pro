"""Join HID, timer, scheduler, swap and observed source changes in microseconds."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from manet_var53c37z16_log import frames, primary, stats
from manet_var53c37z16b_log import END, owner


PHASES = range(2, 10)
RELEASES = (5, 7, 9)
HID = r'manet-z16d: hid p=(\d+) posted=(\d+) read=(\d+) start=(\d+) end=(\d+)\b'
UP = r'\[\s*(\d+)\.(\d{6})\]: manet-c30: auto37 up=([0-3]) ms=\d+ count=26\b'
TIMERS = r'manet-z16d: timers p=(\d+) tid=(\d+) kept=(\d+) other=(\d+) lost=(\d+)\b'
TIMER = r'manet-z16d: T' + r' (\d+)' * 9 + r'\b'
SUBMIT = (r'manet-c30: submitR id=\d+ tid=\d+ same=\d+ at=\d+ gap=\d+ runnable=\d+ '
          r'cpu=\d+ off=\d+ ready=\d+ run=\d+ pri=\d+\b')
PUT = (r'manet-z16: put=\d+ f=\d+ sid=\d+ spans=\d+ cpu=\d+ first=\d+ '
       r'use=\d+ reuse=\d+ delta=\d+ keep=\d+ clear=\d+\b')
SHOW = r'manet-c30: showV n=\d+ f=\d+ sid=\d+ used=\d+ read=\d+ bad=\d+ take=\d+ done=\d+ waitX=\d+\b'


def index(text, regex, key, errors):
    out = {}
    for line in re.findall(regex, text):
        row = {k: int(v) for k, v in re.findall(r'(\w+)=(\d+)', line)}
        if row[key] in out:
            errors.append(f"duplicate {line[:24]} {row[key]}")
            out[row[key]] = None
        else:
            out[row[key]] = row
    return out


def events(text, main, errors):
    result, legacy = {}, {}
    for sec, frac, up in re.findall(UP, text):
        legacy.setdefault(3 + 2 * int(up), set()).add(int(sec)*1000000 + int(frac))
    last = 0
    rows = re.findall(HID, main)
    if len(rows) != main.count('manet-z16d: hid '):
        errors.append('malformed HID record')
    for fields in rows:
        p, stamp, read, start, end = map(int, fields)
        if p in result or p not in PHASES or not last < stamp <= read <= start <= end:
            errors.append(f'invalid HID sequence at {p}')
            continue
        result[p] = dict(posted=stamp, read=read, start=start, end=end, source='hid')
        last = end
    ok = list(result) == list(PHASES) and not errors
    if rows and not ok:
        errors.append('incomplete HID trace')
    # Older logs timestamp the UP print shortly after posting. Keep its
    # different origin explicit. It provides no HID completion timestamp.
    for p, times in legacy.items():
        if p not in result and len(times) == 1:
            result[p] = dict(logged=next(iter(times)), source='auto37_log')
    return result, ok


def wake_trace(main, tid, errors):
    rows = {p: [] for p in RELEASES}
    summaries = {}
    nerr = len(errors)
    for fields in re.findall(TIMER, main):
        p, i, ident, off, soft, hard, pending, start, wake = map(int, fields)
        if (p not in rows or tid != ident or len(rows[p]) != i or
                not 0 < off <= soft <= pending <= start <= wake or hard < soft or
                (rows[p] and rows[p][-1]['wake'] > off)):
            errors.append(f'invalid T {p} {i}')
            continue
        rows[p].append(dict(i=i, off=off, soft=soft, hard=hard, pending=pending,
                            start=start, wake=wake, scheduled_wait=soft-off,
                            slept=wake-off, timer_delay=pending-soft,
                            timer_after_leeway=max(0, pending-hard),
                            queue=start-pending, callback=wake-start, after_due=wake-soft))
    for fields in re.findall(TIMERS, main):
        p, ident, kept, other, lost = map(int, fields)
        if (p not in rows or p in summaries or ident != tid or lost or
                len(rows[p]) != kept or kept + other > 192):
            errors.append(f'invalid timer totals at {p}')
            continue
        summaries[p] = dict(tid=tid, kept=kept, other=other, lost=lost)
    if (sum(map(len, rows.values())) != main.count('manet-z16d: T ') or
            len(summaries) != main.count('manet-z16d: timers ')):
        errors.append('incomplete or malformed timer trace')
    ok = (len(errors) == nerr and len(summaries) == len(RELEASES)
          and all(rows.values()))
    return rows, summaries, ok


def content(row, put, show):
    """The retained atlas offers evidence only when it reuses the previous source."""
    if not put or not show or not (
            put['put'] == show['n'] == show['used'] and put['sid'] == show['sid'] > 0 and
            put['use'] == 1 and put['reuse'] in (0, 1) and show['read'] == 16 and
            not show['bad'] and 1 <= put['spans'] <= 448 and
            put['delta'] <= put['spans'] * 46 and abs(show['done'] - row['done']) <= 1):
        return 'unknown'
    if not put['reuse']:
        return 'fresh'
    if put['delta']:
        return 'changed'
    if put['spans'] == 1 and not put['cpu'] and not put['first']:
        return 'idle'
    return 'zero_delta'


def interval(frame, prev, submit, end, tid):
    a, b, c = frame['begin'], frame['end'], frame['done']
    d = dict(phase=frame['p'], frame=frame['n'], dt=frame['dt'], begin=a, end=b, done=c)
    if not (prev and 0 < a <= b <= c and prev['end'] <= b and
            abs(c - prev['done'] - frame['dt']) <= 1):
        d['incomplete'] = True
        return d
    d.update(before=max(0, a-prev['done']), draw=max(0, b-max(a, prev['done'])),
             after=c-max(prev['done'], b))
    if (end and end['tid'] == tid and end['same'] == end['precise'] == 1
            and 0 <= end['cpu'] <= end['runnable'] <= end['gap']):
        d.update(end_cpu=end['cpu'], end_blocked=end['gap']-end['runnable'],
                 end_queued=end['runnable']-end['cpu'])
    if (submit and submit['at'] == a and
            0 < submit['off'] <= submit['ready'] <= submit['run'] <= a):
        # SwapBegin can run on a helper. Never attribute the helper's
        # wait to display.primary or to the timer waking display.primary.
        d['submit'] = dict(tid=submit['tid'], primary=submit['tid'] == tid,
                           off=submit['off'], ready=submit['ready'], run=submit['run'],
                           dispatch_delay=submit['run']-submit['ready'],
                           run_to_begin=a-submit['run'])
    return d


def first_changed(rows, anchor):
    """Skip any swap already in progress at the chosen input boundary."""
    if not anchor:
        return None
    for r in rows:
        if r['content'] == 'changed' and r['begin'] >= anchor and 'before' in r:
            return dict(frame=r['frame'], begin=r['begin'], done=r['done'],
                        to_begin=r['begin']-anchor, to_done=r['done']-anchor)
    return None


def summarize(rows, event, timers, counts):
    def breakdown(rs):
        return dict(Counter(r['content'] for r in rs))
    late = [r for r in rows if r['dt'] > 50000]
    before = [r for r in late if r.get('before', 0) > 50000]
    changed = [r for r in rows if r['content'] == 'changed']
    elapsed = sum(r['dt'] for r in rows)
    result = dict(n=len(rows), elapsed_us=elapsed, content=breakdown(rows),
                  changed=len(changed), changed_per_second=round(1e6*len(changed)/elapsed, 3) if elapsed else None,
                  slow=len(late), slow_content=breakdown(late),
                  before_50ms=len(before), before_50ms_content=breakdown(before),
                  before_50ms_frames=[r['frame'] for r in before],
                  slow_before_us=stats(r['before'] for r in late if 'before' in r),
                  slow_draw_us=stats(r['draw'] for r in late if 'draw' in r),
                  event=event)
    if event:
        if event['source'] == 'hid':
            result['from_post'] = first_changed(rows, event['posted'])
            result['from_dispatch_end'] = first_changed(rows, event['end'])
        else:
            result['from_auto37_log'] = first_changed(rows, event['logged'])
    if timers is not None:
        result['timers'] = dict(counts=counts,
            after_due_us=stats(t['after_due'] for t in timers),
            pending_after_leeway_us=stats(t['timer_after_leeway'] for t in timers),
            scheduled_wait_us=stats(t['scheduled_wait'] for t in timers),
            queue_us=stats(t['queue'] for t in timers),
            over_2ms=sum(t['after_due'] > 2000 for t in timers),
            joined_before=sum('next_begin' in t for t in timers))
    return result


def analyze(text):
    main, errors = primary(text), []
    ev, hid_ok = events(text, main, errors)
    try:
        tid = owner(text)
    except ValueError:
        tid = None
    trace, counts, trace_ok = wake_trace(main, tid, errors)
    puts, shown = index(main, PUT, 'f', errors), index(main, SHOW, 'f', errors)
    submit, ends = index(main, SUBMIT, 'id', errors), index(main, END, 'id', errors)
    try:
        records = frames(main)
    except ValueError as e:
        records = {}
        errors.append(str(e))
    grouped = {p: [] for p in PHASES}
    rows = []
    for n, frame in sorted(records.items()):
        p = frame['p']
        if p not in grouped:
            continue
        prev, k = records.get(n-1), frame.get('id')
        d = interval(frame, prev, submit.get(k), ends.get(k), tid)
        if d.get('incomplete'):
            errors.append(f'inconsistent frame {n}')
        put = puts.get(n)
        d['content'] = content(frame, put, shown.get(n))
        if d['content'] == 'changed':
            d.update(delta=put['delta'], spans=put['spans'], cpu_spans=put['cpu'])
        if p in trace and 'before' in d:
            hits = [t for t in trace[p] if prev['end'] < t['wake'] <= d['begin']]
            for t in hits:
                t.update(next_begin=n, wake_to_begin=d['begin']-t['wake'])
            d['timer_ids'] = [t['i'] for t in hits]
            if hits:
                d['last_wake_to_begin'] = hits[-1]['wake_to_begin']
                d['max_after_due'] = max(t['after_due'] for t in hits)
        rows.append(d)
        grouped[p].append(d)
    phases = {str(p): summarize(grouped[p], ev.get(p), trace.get(p), counts.get(p)) for p in PHASES}
    content_ok = all(grouped.values()) and all(r['content'] != 'unknown' for r in rows)
    return dict(method=(
        'Microseconds. First changed uses the first confirmed positive atlas delta with SwapBegin '
        'at or after the anchor. No attribution to the input or proof of full-screen change. '
        'fresh is a non-reused snapshot. idle is the one-span zero-delta refresh. '
        'auto37_log is legacy UP log time only. Timer records cover absolute delayed callbacks '
        'waking display.primary after >=2 ms off CPU, not all wakeups or expected refreshes. '
        'soft is the requested deadline and hard includes leeway. wake is the unblock timestamp, '
        'not the subsequent CPU dispatch. Timers join (previous SwapEnd, SwapBegin] by phase. '
        'No timer association proves when pending content became available.'),
        verified=bool(hid_ok and trace_ok and content_ok and not errors), errors=errors,
        hid_verified=hid_ok, timers_verified=trace_ok, content_verified=content_ok,
        owner=tid, phases=phases, rows=rows, timers={str(p): ts for p, ts in trace.items()})


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('log', type=Path)
    cli.add_argument('output', type=Path, nargs='?')
    args = cli.parse_args()
    raw = args.log.read_bytes()
    report = analyze(raw.decode('utf-8', 'replace'))
    report['log_sha256'] = sha256(raw).hexdigest()
    if args.output:
        with args.output.open('x', encoding='utf8') as f:
            json.dump(report, f, indent=2)
            f.write('\n')
        print('verified', report['verified'], 'errors', report['errors'])
        for p in ('5', '7', '8', '9'):
            print(p, report['phases'][p])
    else:
        print(json.dumps(report, indent=2))
