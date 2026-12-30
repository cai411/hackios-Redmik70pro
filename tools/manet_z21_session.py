"""One z21 RAM2c run with the z20f six-core desktop schedule."""
import hashlib
import json
import re
import runpy
import sys
from manet_z20a5_session import ROOT, TOOLS, SERIAL, note
from manet_var53c37z20e_log import check
from manet_z21_analysis import report as ca_report

PAYLOAD='f341e2122e23cab69a54cc2cd5a1e5a9d44f73ee4f6eb6e828a171b29e5fa8e2'
APFS='35a9dc26688043d9d7f4c480ec95869c687faae11d78811abc8c7e3b62b3b2d0'
VERSION='var53c37z21'
IMAGE=VERSION
VARIANT=VERSION+'-auto'
RUN=VARIANT+'-startup-ram2c-container-t351'


def verified_digest(inputs):
    if inputs!=ROOT/'tmp'/IMAGE:
        raise ValueError(inputs)
    lines=(ROOT/'z21-image.log').read_text(encoding='utf-8-sig').splitlines()
    match=re.fullmatch(r'inventory and readback 83917 sha256 ([a-f0-9]{64})',lines[-1] if lines else '')
    if not match or match[1]!=APFS or (inputs/'verified.sha256').read_text().strip()!=match[1]:
        raise ValueError('incomplete z21 image readback')
    return match[1]


def offline():
    """Check the existing artifacts only, including the offline RAM2c loader."""
    runner=runpy.run_path(str(TOOLS/'container-run.py'))
    if runner['SERIAL']!=SERIAL or runner['input_version'](VARIANT,startup='fv896')!=IMAGE:
        raise ValueError('unexpected target')
    digest=verified_digest(ROOT/'tmp'/IMAGE)
    payload=ROOT/'dist'/f'payload-cpu0x6-{VARIANT}.bin'
    if hashlib.sha256(payload.read_bytes()).hexdigest()!=PAYLOAD:
        raise ValueError('unexpected kernel payload')
    runner['run'](VARIANT,payload,'',startup='fv896',verify_only=True)
    return runner,payload,digest


def main():
    from manet_launcher import session_lock
    dist=ROOT/'dist'
    claim=ROOT/'z21-ram-started.txt'
    raw=dist/f'xnu-{RUN}.log'
    report=dist/f'{RUN}.json'
    with session_lock(dist/'launcher'):
        if any(p.exists() for p in (claim,raw,report,dist/f'{RUN}.out',ROOT/'z21-cancel-test')):
            raise FileExistsError('already attempted or cancelled')
        note('Readback complete, checking image and payload')
        runner,payload,digest=offline()
        if (ROOT/'z21-cancel-test').exists() or verified_digest(ROOT/'tmp'/IMAGE)!=digest:
            raise ValueError('cancelled or changed image')
        with claim.open('x') as stream:
            stream.write(digest+'\n')
        try:
            runner['run'](VARIANT,payload,'',startup='fv896',allow_awake=True)
            note('Android recovery verified on _a')
        finally:
            if raw.exists():
                result=check(raw.read_bytes())
                ca=result['ca_z21']=ca_report(raw)
                result['image_sha256']=digest
                with report.open('x') as stream:
                    json.dump(result,stream,indent=2)
                metrics=result['desktop_z20e']
                note(str(metrics['retained']))
                note(str(metrics['manual']))
                note(str({k:v for k,v in ca.items() if k not in ('live','banks')}))
        if not raw.exists() or not result['returned_z19'] or not result['verified_z20a7']:
            raise RuntimeError('incomplete offscreen proof, inspect raw log')
        if not metrics['all_logged'] or metrics['invalid'] or metrics['failures'] or metrics['bad']:
            raise RuntimeError('inspect desktop capture')
        if not ca['direct_confirmed'] or not ca['cache_confirmed']:
            raise RuntimeError('incomplete CA direct or deferred blend evidence')
        note('Checked CA row adoption, the desktop trace and the independent queue 3 draw')


if __name__=='__main__':
    if sys.argv[1:]==['--verify-only']:
        offline()
    elif sys.argv[1:]==['--once']:
        main()
    else:
        raise SystemExit('select --verify-only or --once')
