"""Bounded early-return capture with the original z24 APFS and gestures."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys
import manet_z24_session as original

ROOT=original.ROOT
DIST=original.DIST
TOOLS=original.TOOLS
KERNEL='10a449a8b6e51d5ad5787e42f095655de16e5b5ee27f7aa3f83f306ddc6c71b2'
PRIME='var53c37z24p-auto'
PRIME_KERNEL='078643173dbb7b8205f7688c7d12a6dd63ae5e34ee5540a2b84b569b8ff74bbc'
PRIME_TOUCH='514d9b55ff8ae8ac2a5a131849b62e21aa48d1ddc1335dd6f51ad598dafedcc0'
VARIANTS={'var53c37z24d-auto':295,'var53c37z24early-auto':200,PRIME:295}

def name_for(variant):
    return f'{variant}-startup-ram2c-container-t{VARIANTS[variant]+6}'

def payload_for(variant):
    return DIST/f'payload-cpu0x6-{variant}.bin'

def expected(variant):
    seconds=VARIANTS[variant]
    source=DIST/f'payload-cpu0x6-{original.VARIANT}.bin'
    original.verify_payload(source)
    repack=runpy.run_path(str(TOOLS/'repack-payload.py'))
    entries=repack['parse'](source.read_bytes())
    if [k for k,_ in entries]!=['kernel','identity','cmdline']:
        raise ValueError('Unexpected z24 entries')
    before=dict(entries)
    if sha256(before['kernel']).hexdigest()!=original.KERNEL:
        raise ValueError('Wrong kernel in base')
    folder=DIST/('xnu27-var53c37z24p' if variant==PRIME else 'xnu27-var53c37z24d')
    if variant==PRIME and sha256((folder/'goodix.c').read_bytes()).hexdigest()!=PRIME_TOUCH:
        raise ValueError('Unexpected initial gesture timing')
    for name in ('manet_a750.h','manet_a750_map.h'):
        old=(DIST/'xnu27-var53c37z23'/name).read_bytes()
        if old.count(b'seconds != 345')!=1 or (folder/name).read_bytes()!=old.replace(
                b'seconds != 345',b'(seconds != 295 && seconds != 200)'):
            raise ValueError('Board timing mismatch '+name)
    kernel=(folder/'mach.development.bcm2837').read_bytes()
    if sha256(kernel).hexdigest()!=(PRIME_KERNEL if variant==PRIME else KERNEL):
        raise ValueError('Diagnostic kernel mismatch')
    cmd=before['cmdline']
    if cmd.count(b'loader_return_after=')!=1 or cmd.count(b'loader_return_after=345 ')!=1:
        raise ValueError('Wrong base deadline')
    updated=cmd.replace(b'loader_return_after=345 ',f'loader_return_after={seconds} '.encode())
    result=repack['build']([('kernel',kernel),entries[1]],updated[:-1].decode(),[])
    if repack['parse'](result)!=[('kernel',kernel),entries[1],('cmdline',updated)]:
        raise ValueError('Diagnostic payload readback')
    return result

def verify(variant,path):
    if path!=payload_for(variant) or path.read_bytes()!=expected(variant):
        raise ValueError('Wrong diagnostic payload')

def check_attempt(variant):
    name=name_for(variant)
    claim=ROOT/(variant+'-started.txt')
    if (claim.exists() or (ROOT/'z24-cancel-test').exists() or
            any(DIST.glob('xnu-'+name+'*.log')) or (DIST/(name+'.out')).exists()):
        raise FileExistsError('Attempt already made or cancelled')
    return claim

def claim_boot(variant,path):
    verify(variant,path)
    digest=original.verified_digest(ROOT/'tmp'/original.IMAGE)
    with check_attempt(variant).open('x') as f:
        f.write(digest+'\n'+(PRIME_KERNEL if variant==PRIME else KERNEL)+'\n')

def main(variant,action):
    from manet_launcher import session_lock
    inputs=ROOT/'tmp'/original.IMAGE
    original.verified_digest(inputs)
    runner=original.checked_runner()
    payload=payload_for(variant)
    with session_lock(DIST/'launcher'):
        check_attempt(variant)
        if action=='--build':
            data=expected(variant)
            if not payload.exists():
                with payload.open('xb') as stream:stream.write(data)
            verify(variant,payload)
            print(payload.name,sha256(data).hexdigest())
            return
        if action not in ('--once','--verify-only'):raise ValueError(action)
        verify(variant,payload)
        runner['run_image'](variant,payload,'',inputs/'system.apfs',inputs,
                            startup='fv896',allow_awake=True,verify_only=action=='--verify-only')

if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1] not in VARIANTS:
        raise SystemExit('select diagnostic variant and --build, --verify-only or --once')
    main(*sys.argv[1:])
