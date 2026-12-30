"""One RAM-only z27 capture, no retries."""
from pathlib import Path
from hashlib import sha256
import runpy
import sys
TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parent
DIST=ROOT/'dist'
VARIANT='var53c37z27r-auto'
VARIANTS={VARIANT:295}
INPUTS=ROOT/'tmp/var53c37z27'
PAYLOAD=DIST/'payload-cpu0x6-var53c37z25-auto.bin'
DIGEST='b6c2a5c151333a160400363bec0fbd91cb4b0c1523cd5321591daedd0efbf884'
PIN='1547f725b34ca955e2937eb8679b04389c0432d9ab7e85c2ad686461c8b84a10'
CLAIM=ROOT/(VARIANT+'-started.txt')
def verify(variant,path):
    previous=(ROOT/'z27-ram.log').read_text(encoding='utf-8-sig')
    if ('Loader left Windows device tree' not in previous or 'Android restored on _a' not in previous or
        any(DIST.glob('xnu-var53c37z27-auto-*.log')) or
        (ROOT/'var53c37z27-auto-started.txt').read_text().splitlines()!=[DIGEST,PIN]):
        raise ValueError('Expected incomplete first capture with Android recovery')
    if variant!=VARIANT or path!=PAYLOAD or sha256(path.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unexpected z27 payload')
    if (INPUTS/'verified.sha256').read_text().strip()!=DIGEST:
        raise ValueError('z27 inventory digest')
    if CLAIM.exists() or (ROOT/'z27-cancel-test').exists() or any(DIST.glob('*'+VARIANT+'-startup*')):
        raise FileExistsError('Already attempted or cancelled')
def claim_boot(variant,path):
    verify(variant,path)
    with CLAIM.open('x') as f:f.write(DIGEST+'\n'+PIN+'\n')
if __name__=='__main__':
    from manet_launcher import session_lock
    if sys.argv[1:]!=['--once']:raise SystemExit('requires --once')
    with session_lock(DIST/'launcher'):
        verify(VARIANT,PAYLOAD)
        runpy.run_path(str(TOOLS/'container-run.py'))['run_image'](
            VARIANT,PAYLOAD,'',INPUTS/'system.apfs',INPUTS,startup='fv896',allow_awake=True)
