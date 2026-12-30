"""One RAM-only z37 capture, no retries."""
from pathlib import Path
from hashlib import sha256
import runpy
import sys
TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parent
DIST=ROOT/'dist'
VARIANT='var53c37z37-auto'
VARIANTS={VARIANT:295}
INPUTS=ROOT/'tmp/var53c37z37'
PAYLOAD=DIST/'payload-cpu0x6-var53c37z31-auto.bin'
DIGEST='a295eedcfcf621ee146d6af40ca67f4d3aea522d5c4b5b5820ea08ed832e7707'
PIN='9ba533e3474a72ac23cb9451ba99dfd85494ec03b5e604d455dd79c9cd7dd0d6'
CLAIM=ROOT/(VARIANT+'-started.txt')
def verify(variant,path):
    if variant!=VARIANT or path!=PAYLOAD or sha256(path.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unexpected z37 payload')
    if (INPUTS/'verified.sha256').read_text().strip()!=DIGEST:
        raise ValueError('z37 inventory digest')
    if CLAIM.exists() or (ROOT/'z37-cancel-test').exists() or any(DIST.glob('*'+VARIANT+'-startup*')):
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







