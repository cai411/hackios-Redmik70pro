"""Validate seven merged draws against the same row's native and single-pixel results."""
import json
from pathlib import Path
import re
from statistics import median
import sys

import manet_var53c37z2_log as z2


def records(s, name, keys):
    """Deduplicate identical console and kernel records, but keep conflicting runs."""
    names = keys.split()
    prefix = 'manet-z3: ' + name + ' '
    pattern = prefix + ' '.join(k + r'=([0-9]{1,20})' for k in names) + r'(?![A-Za-z0-9_.])'
    matches = re.findall(pattern, s)
    rows = [dict(zip(names, map(int, row))) for row in sorted(set(matches))]
    return rows, len(matches) == s.count(prefix)


def scanline(s):
    """z2 expects local coordinates. Validate the original window before rebasing."""
    raw = z2.scanline(s)
    src, native = raw['layout'], raw['native']
    crops, clean = records(s, 'crop', 'x w')
    crop = crops[0] if len(crops) == 1 else {}
    valid = bool(src and native and clean and len(crops) == 1)
    if valid:
        width, height = src['w'], src['h']
        valid = bool(crop and 0 < width <= src['stride'] <= 8192 and width <= 4096
                     and 0 < height <= 176 and src['packed'] == 0
                     and crop['w'] == min(230, width) and crop['x'] + crop['w'] <= width)
    if valid:
        x = crop['x'] * 256
        x0, x1 = src['x0'] - x, src['x1'] - x
        y = src['y0']
        valid = (0 <= x0 <= x1 <= (crop['w'] - 1) * 256
                 and y == src['y1'] and 0 <= y <= (height - 1) * 256
                 and native['first'] == (y << 16 | x0) and native['last'] == (y << 16 | x1))
    if valid and width > 230:
        def line(layout):
            return 'manet-z2: source ' + ' '.join(f'{k}={v}' for k, v in layout.items())
        local = dict(src, w=crop['w'], x0=x0, x1=x1)
        adjusted = z2.scanline(s.replace(line(src), line(local)))
        valid = adjusted['layout'] == local
        if valid:
            raw = adjusted
            raw['layout'] = src
    raw.update(crop=crop, crop_valid=valid)
    if not valid:
        raw.update(verified=False, interpolated_multilevel=False)
    return raw


def merged(s, baseline):
    plans, clean_plan = records(s, 'plan', 'rects singles max_q8_milli plan_ns repeats')
    edges, clean_edges = records(s, 'edges', 'count col0 col1')
    edge = edges[0] if len(edges)==1 else {}
    rects, clean_rects = records(s, 'rect', 'id first last left right y err')
    rects.sort(key=lambda r: r['id'])
    runs, clean_runs = records(s, 'run',
        'id rects batches wraps diff bad max guard unwritten point_diff point_max elapsed_ns')
    runs.sort(key=lambda r: r['id'])
    plan = plans[0] if len(plans) == 1 else {}
    complete = bool(clean_plan and clean_runs and clean_rects and plan and plan['repeats'] == 7
                    and clean_edges and edge and edge['count']<=2 and len(rects) == plan['rects']
                    and [r['id'] for r in runs] == list(range(1, 8)))

    def valid_geometry():
        # Verify complete coverage and both recorded native sample centers.
        native = baseline['native']
        if not native:
            return False
        cursor = singles = copied = 0
        for i, rect in enumerate(rects):
            start, end = rect['first'], rect['last']
            left, right, y = rect['left'], rect['right'], rect['y']
            if (rect['id'] != i or cursor != start or not start <= end < 256
                    or left > right or y != native['first'] >> 16):
                return False
            n = end - start + 1
            if right > 229*256:
                # Plateau sampled inside four identical copies of one edge column.
                if (copied>=edge['count'] or left!=(231+4*copied)*256 or right!=left+256
                        or rect['err'] or n<2 or (start!=0 and end!=255)):
                    return False
                col=edge['col'+str(copied)]
                if col>=baseline['crop']['w'] or col*256!=(native['first' if not start else 'last']&65535):
                    return False
                copied+=1
                cursor=end+1
                continue
            span = right - left + 256
            if start == 0:
                error = 2*n*(left - 128 - (native['first'] & 65535)) + span
                if abs(error)*1000 > 2*n*rect['err']:
                    return False
            if end == 255:
                error = 2*n*(right + 128 - (native['last'] & 65535)) - span
                if abs(error)*1000 > 2*n*rect['err']:
                    return False
            singles += n == 1
            cursor = end + 1
        return (cursor == 256 and singles == plan['singles'] and copied==edge['count']
                and max(r['err'] for r in rects) == plan['max_q8_milli'])

    def valid_run(r):
        return (r['rects'] == plan['rects'] and r['batches'] == 1 and r['wraps'] <= 1
                and r['bad'] == r['guard'] == r['unwritten'] == 0 and r['elapsed_ns'] > 0
                and all(r[p+'diff'] <= 256 and r[p+'max'] <= 2
                        and bool(r[p+'diff']) == bool(r[p+'max']) for p in ('', 'point_')))

    verified = bool(complete and 1 <= plan['rects'] <= 8 and plan['singles'] < plan['rects']
                    and plan['max_q8_milli'] <= 1000 and valid_geometry() and all(map(valid_run, runs))
                    and not re.search(r'manet-z3: (failed|skip|mismatch|error|fallback)', s))
    point = baseline['job'].get('elapsed_ns')
    middle = median(r['elapsed_ns'] for r in runs) if complete else None
    total = plan['plan_ns'] + middle if complete else None
    measurable = bool(complete and point and point > 0 and middle > 0)
    return dict(plan=plan, edges=edge, rectangles=rects, runs=runs, complete=complete, verified=verified,
                baseline_ns=point, median_ns=middle, plan_plus_median_ns=total,
                median_over_point=middle / point if measurable else None,
                plan_plus_median_over_point=total / point if measurable else None,
                faster_with_plan=total < point if measurable else None)


def check(s):
    report = z2.check(s)
    row = report['scanline'] = scanline(s)
    report['verified_z2'] = report['verified_w'] and row['verified']
    group = report['merged'] = merged(s, row)
    report['verified_z3'] = bool(report['verified_z2'] and row['interpolated_multilevel']
                                 and group['verified'])
    return report


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')), indent=2))
