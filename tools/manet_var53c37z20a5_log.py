"""Correlate one synchronous Turnip request with the z20 kernel/texture lifecycle."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from manet_var53c37z20_log import (prior, live_transcript, primary, need, warmup,
                                  layers, surface_import, retirement)


def trace(text):
    main = primary(live_transcript(text)[0])
    # Timing printk can be interrupted mid-word. Accept only these two
    # timing records and never consume a second manet event as a prefix.
    prefix = (r'(?:(?:MiniIOSurface: \d+ big surfaces made, \d+ us each: |'
              r'MiniIOMobileFramebuffer: from one frame to the next: \d+ times under )'
              r'(?:(?!manet-)[^\r\n]){0,256}(?=manet-z20i: (?:surface|request) sid=))?')
    events = list(re.finditer('^'+prefix+r'manet-z20i: ([^\r\n]+)', main, re.M))
    rows = [m[1] for m in events]
    result = dict(verified=False, events=rows, stage='surface')
    try:
        def row(i, pattern):
            m = re.fullmatch(pattern, rows[i]) if i < len(rows) else None
            need(m is not None, 'missing or invalid ' + pattern.split()[0])
            return m
        surface = row(0, r'surface sid=([1-9]\d*) bytes=(\d+) layout=([01]) trace=([01])')
        sid = surface[1]
        result.update(sid=int(sid), surface_bytes=int(surface[2]), layout=surface[3]=='1')
        need(result['layout'] and result['surface_bytes']==5963776, 'unexpected IOSurface layout')
        result['stage'] = 'trace'
        need(surface[4]=='1', 'Turnip diagnostic hook unavailable')
        result['stage'] = 'host_request'
        req = row(1, rf'request sid={sid} bytes=(\d+) host=([01]) aligned4=([01]) '
                     r'aligned16=([01]) pixels=([01]) enabled=([01])')
        result.update(request_bytes=int(req[1]), host_allocation=req[2]=='1',
                      aligned_4k=req[3]=='1', aligned_16k=req[4]=='1',
                      original_pixels=req[5]=='1', host_import_enabled=req[6]=='1')
        need(result['host_allocation'] and result['aligned_4k'], 'Turnip host type or 4 KiB alignment')
        need(result['host_import_enabled'], 'Darwin host import disabled')
        result['stage'] = 'bo_import'
        imp = row(2, rf'import sid={sid} handle=(\d+) rc=([0-9a-f]+)')
        h = imp[1]
        result.update(handle=int(h), import_rc=int(imp[2], 16))
        # Preserve the actual return code even if the request used the wrong alias.
        need(result['request_bytes']==5963776, 'unexpected BoImport byte count')
        need(result['aligned_16k'], 'BoImport requires 16 KiB alignment')
        need(result['original_pixels'], 'BoImport did not use the registered pixel start')
        need(result['import_rc'] == 0 and 0 < int(h) <= 0xffffffff, 'BoImport refused')
        result['stage'] = 'bo_map'
        stage = row(3, rf'map sid={sid} handle={h} rc=([0-9a-f]+) matched=([01])')
        result['map_rc'] = int(stage[1], 16)
        need(result['map_rc'] == 0 and stage[2] == '1', 'BoMap refused or reply mismatch')
        result['stage'] = 'texture'
        need(len(events) == 4, 'duplicated import trace')
        proof = surface_import(text)
        need(proof['mapped'] and proof['sid'] == int(sid) and proof['handle'] == int(h),
             'kernel or texture identity mismatch')
        def pos(pattern):
            matches = list(re.finditer(r'^manet-' + pattern + r'\r?$', main, re.M))
            need(len(matches) == 1, 'ambiguous ' + pattern)
            return matches[0].start()
        need(pos('z20: begin offscreen=828x1792 row=3328') < events[0].start() <
             events[1].start() < pos(f'z20k: import={h} sid={sid} bytes=5963776') <
             events[2].start() < pos(rf'z18k: reserve={h} va=[0-9a-f]+ bytes=5963776') <
             events[3].start() < pos(f'z20: surface={sid} imported=1'), 'import event order')
        need(len(re.findall(r'^manet-z20: surface=', main, re.M)) == 1 and
             'manet-z20: offscreen only,' not in main, 'fallback or multiple surfaces')
        result['stage'] = 'release'
        need(proof['released'], 'missing ordered release')
        result.update(stage='complete', verified=True)
    except ValueError as exc:
        result['error'] = str(exc)
    return result


def check(raw):
    text = raw.decode('utf8', 'replace')
    report = prior(text)
    report.update(warmup_z20=warmup(text), layers_z20=layers(text),
                  surface_z20=surface_import(text), retirement_z20=retirement(text),
                  trace_z20a5=trace(text), log_sha256=hashlib.sha256(raw).hexdigest())
    report['import_verified_z20a5'] = all((report['metal_z19']['verified'],
        report['retirement_z20']['verified'], report['layers_z20'].get('imported', False),
        report['surface_z20']['mapped'], report['surface_z20']['released'],
        report['trace_z20a5']['verified']))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('log', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    report = check(args.log.read_bytes())
    with args.output.open('x') as f:
        json.dump(report, f, indent=2)
    print(report['trace_z20a5'])
    print('import verified', report['import_verified_z20a5'])
    raise SystemExit(0 if report['import_verified_z20a5'] else 1)
