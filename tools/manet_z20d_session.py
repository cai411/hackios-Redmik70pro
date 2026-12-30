"""Single RAM run for queue 3 draw verification. Never treat dispatch as FPS."""
import hashlib
import json
import runpy
import sys
from manet_z20a5_session import ROOT, TOOLS, SERIAL, note, wait_phone
from manet_var53c37z20d_log import check

PAYLOAD='4a1fc028077d069f4329a08ae7a8afaafbd7c780881265e3abb685bba76080a3'
VERSION='var53c37z20d'
VARIANT=VERSION+'-auto'
RUN=VARIANT+'-startup-ram2c-container-t351'


from manet_z20a7_session import verified_digest
IMAGE='var53c37z20a7'


def main():
    from manet_launcher import session_lock
    note('Readback complete, checking image and payload')
    runner=runpy.run_path(str(TOOLS/'container-run.py'))
    dist=ROOT/'dist'
    claim=ROOT/'z20d-ram-started.txt'
    raw=dist/f'xnu-{RUN}.log'
    report=dist/f'{RUN}.json'
    with session_lock(dist/'launcher'):
        if any(p.exists() for p in (claim,raw,report,dist/f'{RUN}.out',ROOT/'z20d-cancel-test')):
            raise FileExistsError('already attempted or cancelled')
        if runner['SERIAL']!=SERIAL or runner['input_version'](VARIANT,startup='fv896')!=IMAGE:
            raise ValueError('unexpected target')
        digest=verified_digest(ROOT/'tmp'/IMAGE)
        payload=runner['build'](VARIANT)
        if hashlib.sha256(payload.read_bytes()).hexdigest()!=PAYLOAD:
            raise ValueError('unexpected kernel payload')
        runner['run'](VARIANT,payload,'',startup='fv896',verify_only=True)
        if (ROOT/'z20d-cancel-test').exists() or verified_digest(ROOT/'tmp'/IMAGE)!=digest:
            raise ValueError('cancelled or changed image')
        with claim.open('x') as stream:
            stream.write(digest+'\n')
        try:
            runner['run'](VARIANT,payload,'',startup='fv896',allow_awake=True)
            note('Android recovery verified on _a')
        finally:
            if raw.exists():
                result=check(raw.read_bytes())
                result['image_sha256']=digest
                with report.open('x') as stream:
                    json.dump(result,stream,indent=2)
                note(str(result['desktop_z20d']))
                note(str(result['cadence_z20a9'].get('phases')))
        if not raw.exists() or not result['returned_z19'] or not result['verified_z20a7']:
            raise RuntimeError('incomplete draw proof, inspect raw log')


if __name__=='__main__':
    if sys.argv[1:]!=['--once']:
        raise SystemExit('requires --once')
    main()
