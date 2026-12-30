"""Bound actual CA23 adoption by counts of stage output pixels."""
from hashlib import sha256
import json
import sys
from manet_z22_coverage import cpu_stages, legacy_blends
from manet_z23_layers import DIST, analyze, primary, live_transcript


def summarize(main, *, require_texture=False):
    layers = analyze(main,require_texture=require_texture)
    if layers['errors']:
        raise ValueError(layers['errors'])
    if not layers['kernel_ca22'] or any(layers['kernel_ca22'].values()):
        raise ValueError('CA22 not isolated')
    stages = cpu_stages(main)
    eligible, neon, hits = legacy_blends(main)
    # zb_dump already subtracted c23_served. CPU per-phase rows do not
    # include the fixed-width 256 path. Only re-add adopted results, never
    # unconsumed atlas rows, CPU audit calculations, or display scaling.
    for s, a in zip(stages, layers['groups'], strict=True):
        base = sum(s.values())
        if not base:
            raise ValueError('empty phase')
        fresh = a['direct'] + a['first']
        used = fresh + a['reuse']
        count = base + used
        s.update(direct=a['direct'], first_span=a['first'], reused_span=a['reuse'],
                 observed_min=count, fresh_ceiling=fresh/count, adopted_ceiling=used/count)
    total = sum(s['observed_min'] for s in stages) + 256*eligible
    spans = layers['gpu_first_pixels'] + layers['reused_pixels']
    if sum(s['first_span']+s['reused_span'] for s in stages) != spans:
        raise ValueError('different span totals')
    texture=layers.get('texture',{})
    texture_used=texture.get('first',0)+texture.get('reuse',0)
    return dict(groups=stages, fixed_width_pixels=spans-texture_used+256*eligible,
                texture_pixels_used=texture_used, legacy_neon=256*neon,
                legacy_hits=256*hits, total_min=total, fresh_pixels=layers['new_pixels'],
                adopted_pixels=layers['adopted_pixels'], audit_pixels=layers['client']['pixels'],
                fresh_ceiling=layers['new_pixels']/total, adopted_ceiling=layers['adopted_pixels']/total,
                note='Stage pixel counts are not GPU time or screen pixels. Texture hits are separate from fixed-width calls. '
                     'Legacy fixed-width calls lack phase tags and appear only in the full-run denominator.')


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['z23'], ['z24']):
        raise SystemExit('expected z23 or z24')
    version=sys.argv[1] if len(sys.argv)>1 else 'z23'
    path, = DIST.glob(f'xnu-var53c37{version}-auto-startup-ram2c-container-t351*.log')
    raw = path.read_bytes()
    report = summarize(primary(live_transcript(raw.decode('utf8','replace'))[0]), require_texture=version=='z24')
    report.update(source=path.name, sha256=sha256(raw).hexdigest())
    (DIST/f'desktop-{version}-coverage.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print(report['fresh_pixels'], report['adopted_pixels'], report['total_min'])
    print(report['groups'][1])
