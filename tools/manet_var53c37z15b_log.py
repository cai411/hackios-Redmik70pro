"""Check capture ownership and the first displayed warm frame on the same boot."""
import json
from pathlib import Path
import re
import sys

from manet_var53c37z15a_log import check as z15a, MSG
from manet_z20_prime import valid_prime


def timing(text):
    primary = text.partition(MSG)[0].split('--- kept lines (', 1)[0]
    proof = dict(verified=False)

    def one(pattern):
        rows = list(re.finditer('^' + pattern + r'\r?$', primary, re.M))
        if len(rows) != 1:
            raise ValueError(f'expected one {pattern.split(" ")[1]} record, got {len(rows)}')
        return rows[0]

    try:
        if 'manet-z15b: timeout' in text or 'auto37 stop=' in text:
            raise ValueError('automatic sequence stopped')
        trigger = one('manet-gpu: c27 trigger=1 first=0')
        submit = one('manet-gpu: c19 submit=4 bg=0xff2655b0 previous=3')
        window = one(r'manet-z15b: window ticket=4 start=(\d+) open=(\d+)')
        cold = one(r'manet-gpu: c26 cold capture=(\d+)/(\d+) start=(\d+) ready=(\d+) '
                   r'kick=(\d+) retired=(\d+) checked=(\d+)')
        start, opened = map(int, window.groups())
        first, second, stamp, ready, kick, retired, checked = map(int, cold.groups())
        proof.update(service_lead_ns=first-start, window_lead_ns=first-opened)
        if not (trigger.start() < submit.start() < window.start() < cold.start()
                and 0 < start == stamp <= opened < first < second <= kick < retired <= checked
                and start < ready <= kick):
            raise ValueError('service did not own the window before capture')

        armed = one(r'manet-c30: auto37 armed=(\d+) reader=1')
        live = one(r'manet-z4: ready at=(\d+)')
        prime = one(r'manet-z4a: prime ms=(\d+) due=(\d+) at=(\d+)')
        show = one(r'manet-c30: showV n=1 f=(\d+) sid=(\d+) used=1 read=16 bad=0 '
                   r'take=(\d+) done=(\d+) waitX=\d+')
        gate = one(r'manet-z15b: gate plan=(\d+) due=(\d+) ms=(\d+) shown=(\d+)')
        down = one(r'manet-z4: down ms=(\d+) due=(\d+) at=(\d+)')
        planned, due, ms, frame = map(int, gate.groups())
        prime_ms, target, at = map(int, prime.groups())
        shown, sid, take, done = map(int, show.groups())
        actual, requested, when = map(int, down.groups())
        proof.update(planned_ms=planned, scheduled_ms=due, down_ms=actual,
                     delay_ms=actual-planned, first_shown=shown, shown_lead_us=when-done)
        if not (planned == max(244000, int(armed[1])+2000)
                and due == target == requested == (planned if prime_ms < planned else prime_ms+100)
                and valid_prime(primary,prime_ms,due) and due <= ms == actual < planned+1500
                and armed.start() < live.start() < prime.start() < show.start() < gate.start() < down.start()
                and int(live[1]) <= at <= take <= done < when and sid and frame == shown > 0):
            raise ValueError('first DOWN lacked a confirmed warm frame or missed its deadline')
        proof['verified'] = True
    except ValueError as exc:
        proof['error'] = str(exc)
    return proof


def check(text):
    report = z15a(text)
    proof = timing(text)
    frames = report['stream_with_prime']['prime_frames']
    report['timing_z15b'] = proof
    report['verified_z15b'] = bool(report['verified_z15a'] and proof['verified']
                                   and frames and frames[0] == proof['first_shown']
                                   and report['timing_and_ring_z7']['ring_positions_match'])
    return report


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(encoding='utf8', errors='replace')), indent=2))
