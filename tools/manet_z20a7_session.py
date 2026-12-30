"""Single RAM run for queue 3 draw verification. Never treat dispatch as FPS."""
import hashlib
import json
import re
import runpy
import sys
import time
from manet_z20a5_session import ROOT, TOOLS, SERIAL, note, wait_phone
from manet_var53c37z20a7_log import check

PAYLOAD='b240178ecb360ded273518b15c098bb90c299b0cfaf48860f2cebbbd327947c8'
VERSION='var53c37z20a7'
VARIANT=VERSION+'-auto'
RUN=VARIANT+'-startup-ram2c-container-t351'


def verified_digest(inputs):
    if inputs!=ROOT/'tmp'/VERSION:
        raise ValueError(inputs)
    line=(ROOT/'z20a7-image.log').read_text().strip().splitlines()[-1]
    match=re.fullmatch(r'inventory and readback 83917 sha256 ([a-f0-9]{64})',line)
    if not match or (inputs/'verified.sha256').read_text().strip()!=match[1]:
        raise ValueError('incomplete image readback')
    return match[1]


def main():
    from manet_launcher import session_lock
    until=time.monotonic()+1200
    while not (ROOT/'tmp'/VERSION/'verified.sha256').is_file():
        if (ROOT/'z20a7-cancel-test').exists() or time.monotonic()>until:
            raise RuntimeError('cancelled or image timed out')
        if (ROOT/'z20a7-image.err').stat().st_size:
            raise RuntimeError('inspect image packing errors')
        time.sleep(10)
    note('Readback complete, checking image and payload')
    runner=runpy.run_path(str(TOOLS/'container-run.py'))
    dist=ROOT/'dist'
    claim=ROOT/'z20a7-ram-started.txt'
    raw=dist/f'xnu-{RUN}.log'
    report=dist/f'{RUN}.json'
    with session_lock(dist/'launcher'):
        if any(p.exists() for p in (claim,raw,report,dist/f'{RUN}.out',ROOT/'z20a7-cancel-test')):
            raise FileExistsError('already attempted or cancelled')
        if runner['SERIAL']!=SERIAL or runner['input_version'](VARIANT,startup='fv896')!=VERSION:
            raise ValueError('unexpected target')
        digest=verified_digest(ROOT/'tmp'/VERSION)
        payload=runner['build'](VARIANT)
        if hashlib.sha256(payload.read_bytes()).hexdigest()!=PAYLOAD:
            raise ValueError('unexpected kernel payload')
        runner['run'](VARIANT,payload,'',startup='fv896',verify_only=True)
        wait_phone(runner)
        if (ROOT/'z20a7-cancel-test').exists() or verified_digest(ROOT/'tmp'/VERSION)!=digest:
            raise ValueError('cancelled or changed image')
        with claim.open('x') as stream:
            stream.write(digest+'\n')
        try:
            runner['run'](VARIANT,payload,'',startup='fv896',allow_awake=False)
            note('Android recovery verified on _a')
        finally:
            if raw.exists():
                result=check(raw.read_bytes())
                result['image_sha256']=digest
                with report.open('x') as stream:
                    json.dump(result,stream,indent=2)
                note(str(result['draw_z20a7']))
        if not raw.exists() or not result['returned_z19'] or not result['verified_z20a7']:
            raise RuntimeError('incomplete draw proof, inspect raw log')


if __name__=='__main__':
    if sys.argv[1:]!=['--once']:
        raise SystemExit('requires --once')
    main()
