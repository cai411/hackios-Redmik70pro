"""One RAM-only z77 capture, no retries."""
from pathlib import Path
from hashlib import sha256
import runpy
import sys
TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parent
DIST=ROOT/'dist'
VARIANT='var53c37z77-auto'
VARIANTS={VARIANT:230}
INPUTS=ROOT/'tmp/var53c37z77'
PAYLOAD=DIST/'payload-cpu0x6-var53c37z72-timing.bin'
DIGEST='a3c5c69a41dc4bb508ac859791065d127bd79cc64195e85501d88090b9e7405a'
PIN='e29dcbe76dbcedc0cc664b0207ea4680554683eb25a2a6131b2df1dc7d6f342f'
CLAIM=ROOT/(VARIANT+'-started.txt')
def verify(variant,path):
    if variant!=VARIANT or path!=PAYLOAD or sha256(path.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unexpected z77 payload')
    if (INPUTS/'verified.sha256').read_text().strip()!=DIGEST:
        raise ValueError('z77 inventory digest')
    if CLAIM.exists() or (ROOT/'z77-cancel-test').exists() or any(DIST.glob('*'+VARIANT+'-startup*')):
        raise FileExistsError('Already attempted or cancelled')
def claim_boot(variant,path):
    verify(variant,path)
    with CLAIM.open('x') as f:f.write(DIGEST+'\n'+PIN+'\n')
last_segment=-1
def report_digest(done,total):
    global last_segment
    segment=done*10//total
    if segment!=last_segment:
        print('Preflight APFS',done,'/',total,flush=True)
        last_segment=segment
if __name__=='__main__':
    from manet_launcher import session_lock
    if sys.argv[1:]!=['--once']:raise SystemExit('requires --once')
    with session_lock(DIST/'launcher'):
        verify(VARIANT,PAYLOAD)
        runpy.run_path(str(TOOLS/'container-run.py'))['run_image'](
            VARIANT,PAYLOAD,'',INPUTS/'system.apfs',INPUTS,startup='fv896',allow_awake=True,
            hash_progress=report_digest)
