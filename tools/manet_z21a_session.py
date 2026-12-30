"""Verify the three-plane build offline, or explicitly request one RAM2c trial."""
from hashlib import sha256
from pathlib import Path
import runpy
import re
import sys

TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parent
IMAGE='var53c37z21a'
VARIANT=IMAGE+'-auto'
KERNEL='c6c253c353cc65f03ac5a7e44e3a60c00b4f89c669ffc7f81c2fc02924b8fdbd'
PAYLOAD='e6192e70f16d2e1609b1a7c3938b56d858aa134bf657c3a99a9bd9965c6a01aa'
APFS='75ee0996927ee342499d79b74700f409d74d3b742e24250760d775b5c9410229'

def verified_digest(inputs):
    return check_volume(inputs,'z21a',APFS)

def check_volume(inputs,version,digest):
    if version not in ('z21a','z21b') or inputs!=ROOT/'tmp'/('var53c37'+version):
        raise ValueError('Wrong three-plane image folder')
    log=(ROOT/f'{version}-image.log').read_text(encoding='utf-8-sig').splitlines()
    if (not re.fullmatch('[a-f0-9]{64}',digest) or not log or
        log[-1]!='inventory and readback 83917 sha256 '+digest or
        (inputs/'verified.sha256').read_text().strip()!=digest):
        raise ValueError('No matching complete APFS inventory')
    return digest

def artifacts(version='z21a',digest=APFS):
    image='var53c37'+version
    variant=image+'-auto'
    runner=runpy.run_path(str(TOOLS/'container-run.py'))
    if (runner['input_version'](variant,startup='fv896')!=image or
        runner['PROFILES'][variant]!=runner['PROFILES']['var53c37z20f-auto']):
        raise ValueError('Wrong profile or image selection')
    check_volume(ROOT/'tmp'/image,version,digest)
    dist=ROOT/'dist'
    payload=dist/f'payload-cpu0x6-{variant}.bin'
    # z21b changes only the renderer and uses the same z21a kernel and payload.
    kernel=dist/f'xnu27-{IMAGE}'/'mach.development.bcm2837'
    binary=kernel.read_bytes()
    for f,h,data in [(kernel,KERNEL,binary),(payload,PAYLOAD,payload.read_bytes())]:
        if sha256(data).hexdigest()!=h:
            raise ValueError('Unexpected build '+str(f))
    for marker in (b'manet-c30: CA21A k ',b'manet-c30: CA21 k ',b'manet-c30: D31 '):
        if marker not in binary:raise ValueError(marker)
    return runner,payload

def offline(version='z21a',digest=APFS):
    runner,payload=artifacts(version,digest)
    runner['run']('var53c37'+version+'-auto',payload,'',startup='fv896',verify_only=True)

def once(version='z21a',digest=APFS):
    import json
    from manet_launcher import session_lock
    from manet_z20a5_session import SERIAL,note
    from manet_z21_analysis import report
    from manet_var53c37z20e_log import check
    dist=ROOT/'dist'
    variant='var53c37'+version+'-auto'
    run=variant+'-startup-ram2c-container-t351'
    claim=ROOT/f'{version}-ram-started.txt'
    raw=dist/f'xnu-{run}.log'
    summary=dist/f'{run}.json'
    with session_lock(dist/'launcher'):
        if any(p.exists() for p in (claim,raw,summary,dist/f'{run}.out',ROOT/f'{version}-cancel-test')):
            raise FileExistsError('already attempted or cancelled')
        runner,payload=artifacts(version,digest)
        if runner['SERIAL']!=SERIAL:raise ValueError('unexpected device')
        note(version+' payload and kernel matched. Verifying RAM2c before boot')
        with claim.open('x') as f:f.write(digest+'\n')
        try:
            # The existing runner verifies the APFS, startup package, USB
            # target, Android state and original slot before reboot.
            runner['run'](variant,payload,'',startup='fv896',allow_awake=True)
            note('Android recovery verified on _a')
        finally:
            if raw.exists() and raw.stat().st_size:
                result=check(raw.read_bytes())
                result['ca_'+version]=ca=report(raw)
                result.update(image_sha256=digest,payload_sha256=PAYLOAD,kernel_sha256=KERNEL)
                with summary.open('x') as f:json.dump(result,f,indent=2)
                m=result['desktop_z20e']
                note(str(m['retained']))
                note(str(dict(errors=ca['errors'],direct=ca['direct_rows'],
                              stacks=ca['stacks']['used'],multi=ca['full_surface_multilayer_swaps'])))
        if not raw.exists() or not raw.stat().st_size:raise RuntimeError('Missing capture')
        if not m['all_logged'] or m['invalid'] or m['bad'] or m['failures']:
            raise RuntimeError('Inspect desktop capture')
        if not result['returned_z19'] or not result['verified_z20a7']:
            raise RuntimeError('Inspect independent Metal readback')
        if not ca['direct_confirmed'] or not ca['cache_confirmed'] or not ca['stacks']['verified']:
            raise RuntimeError('Inspect CA adoption evidence')
        note('Desktop log and CA checks passed')

if __name__=='__main__':
    if sys.argv[1:]==['--verify-only']:offline()
    elif sys.argv[1:]==['--once']:once()
    else:raise SystemExit('select --verify-only or --once')
