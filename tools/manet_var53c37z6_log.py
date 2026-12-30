"""Separate framework discovery, pixel results and independent GPU attribution."""
import json
from pathlib import Path
import re
import sys
from manet_var53c37z5_log import check as baseline


def metal(s):
    rows = list(dict.fromkeys(re.findall(r'manet-z6: ([^\r\n]+)', s)))
    def one(pattern):
        hits = [m.groups() for row in rows if (m := re.fullmatch(pattern, row))]
        return hits[0] if len(hits) == 1 else ()
    service = {k: one(k+r'=(\d)') for k in ('AGXAccelerator','IOAccelerator','HakiosGPU')}
    api = one(r'framework=(\d) create=(\d)')
    device = one(r'device=(\d) class=(\S+) name=(.*)')
    native = api == ('1','1') and device[:2] == ('1','NMV2MetalDevice')
    pixels = (native and one(r'status=(\d+)') == ('4',)
              and one(r'triangle red=(\d+) bad=(\d+)') == ('1152','0')
              and not any(re.search('failed|skip|exception', row) for row in rows))
    return dict(rows=rows, services={k:int(v[0]) if v else None for k,v in service.items()},
                api_available=api==('1','1'), default_device=bool(device and device[0]=='1'),
                default_device_reported=bool(device), native_device=native,
                triangle_pixels_ok=pixels, hardware_submission_confirmed=False)


def check(s):
    d = baseline(s)
    d['metal_z6'] = metal(s)
    return d


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1]).read_text(errors='replace')),indent=2))
