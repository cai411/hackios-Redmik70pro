"""One RAM-only z85 capture, no retries."""
from pathlib import Path
from hashlib import sha256
import runpy
import sys
TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parent
DIST=ROOT/'dist'
VARIANT='var53c37z85b-auto'
VARIANTS={VARIANT:230}
INPUTS=ROOT/'tmp/var53c37z85'
PAYLOAD=DIST/'payload-cpu0x6-var53c37z72-timing.bin'
DIGEST='ad9601a3cee06ed6426f6731e658579372a0624336afa139d6592a6434ec54c5'
PIN='e29dcbe76dbcedc0cc664b0207ea4680554683eb25a2a6131b2df1dc7d6f342f'
CLAIM=ROOT/(VARIANT+'-started.txt')
def verify(variant,path):
    if any(DIST.glob('xnu-var53c37z85-auto-startup*')):raise ValueError('previous transcript available')
    prior=(ROOT/'z85-ram.log').read_text(encoding='utf8',errors='replace')
    if 'Android restored on _a' not in prior or 'No loader after bounded wait' not in prior:
        raise ValueError('previous session recovery or failure not confirmed')
    if (ROOT/'z85-cancel-test').exists():raise ValueError('cancelled')
    if variant!=VARIANT or path!=PAYLOAD or sha256(path.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unexpected z85 payload')
    if (INPUTS/'verified.sha256').read_text().strip()!=DIGEST:
        raise ValueError('z85 inventory digest')
    if CLAIM.exists() or (ROOT/'z85b-cancel-test').exists() or any(DIST.glob('*'+VARIANT+'-startup*')):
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
