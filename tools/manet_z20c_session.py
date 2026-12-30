"""Single RAM run for queue 3 draw verification. Never treat dispatch as FPS."""
import hashlib
import json
import runpy
import sys
from manet_z20a5_session import ROOT, TOOLS, SERIAL, note, wait_phone
from manet_var53c37z20c_log import check

PAYLOAD='7fbadcd371ce4f4517dd2c49f0a245a9c368a56e04e533a21729f9eae8564ab1'
VERSION='var53c37z20c'
VARIANT=VERSION+'-auto'
RUN=VARIANT+'-startup-ram2c-container-t351'


from manet_z20a7_session import verified_digest
IMAGE='var53c37z20a7'


def main(resume=False, capture_retry=False):
    from manet_launcher import session_lock
    note('Readback complete, checking image and payload')
    runner=runpy.run_path(str(TOOLS/'container-run.py'))
    dist=ROOT/'dist'
    claim=ROOT/'z20c-ram-started.txt'
    suffix='a' if capture_retry else ''
    raw=dist/f'xnu-{RUN}{suffix}.log'
    report=dist/f'{RUN}{suffix}.json'
    with session_lock(dist/'launcher'):
        if resume:
            # First preflight exited before reboot when the screen woke up.
            if claim.read_text().strip()!=verified_digest(ROOT/'tmp'/IMAGE):
                raise ValueError('different image')
            claim=ROOT/'z20c-ram-retry.txt'
        if capture_retry:
            if (dist/f'xnu-{RUN}.log').exists() or 'Fastboot enumeration timed out' not in (dist/f'{RUN}.out').read_text():
                raise ValueError('not a failed USB capture')
            claim=ROOT/'z20c-capture-retry.txt'
        if any(p.exists() for p in (claim,raw,report,dist/f'{RUN}{suffix}.out',ROOT/'z20c-cancel-test')):
            raise FileExistsError('already attempted or cancelled')
        if runner['SERIAL']!=SERIAL or runner['input_version'](VARIANT,startup='fv896')!=IMAGE:
            raise ValueError('unexpected target')
        digest=verified_digest(ROOT/'tmp'/IMAGE)
        payload=runner['build'](VARIANT)
        if hashlib.sha256(payload.read_bytes()).hexdigest()!=PAYLOAD:
            raise ValueError('unexpected kernel payload')
        runner['run'](VARIANT,payload,suffix,startup='fv896',verify_only=True)
        if not resume: wait_phone(runner)
        if (ROOT/'z20c-cancel-test').exists() or verified_digest(ROOT/'tmp'/IMAGE)!=digest:
            raise ValueError('cancelled or changed image')
        with claim.open('x') as stream:
            stream.write(digest+'\n')
        try:
            runner['run'](VARIANT,payload,suffix,startup='fv896',allow_awake=resume)
            note('Android recovery verified on _a')
        finally:
            if raw.exists():
                result=check(raw.read_bytes())
                result['image_sha256']=digest
                with report.open('x') as stream:
                    json.dump(result,stream,indent=2)
                note(str(result['presentation_z20c']))
                note(str(result['cadence_z20a9'].get('phases')))
        if not raw.exists() or not result['returned_z19'] or not result['verified_z20a7']:
            raise RuntimeError('incomplete draw proof, inspect raw log')


if __name__=='__main__':
    if sys.argv[1:] not in (['--once'],['--retry-awake'],['--capture-retry-awake']):
        raise SystemExit('requires --once')
    main(sys.argv[1]!="--once",sys.argv[1]=="--capture-retry-awake")

