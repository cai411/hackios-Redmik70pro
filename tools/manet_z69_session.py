"""One RAM-only z69 capture, no retries."""
from pathlib import Path
from hashlib import sha256
import runpy
import sys
TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parent
DIST=ROOT/'dist'
VARIANT='var53c37z69-auto'
VARIANTS={VARIANT:230}
INPUTS=ROOT/'tmp/var53c37z69'
PAYLOAD=DIST/'payload-cpu0x6-var53c37z69-auto.bin'
DIGEST='63128270aee4ea9f1db8ed2535ec8b32ada157bfdd062cc3382816912af23354'
PIN='3173d57462134da084e817fb9b6328d039f6f47a7a1308a89440a5118c542cdf'
CLAIM=ROOT/(VARIANT+'-started.txt')
def verify(variant,path):
    if variant!=VARIANT or path!=PAYLOAD or sha256(path.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unexpected z69 payload')
    if (INPUTS/'verified.sha256').read_text().strip()!=DIGEST:
        raise ValueError('z69 inventory digest')
    if CLAIM.exists() or (ROOT/'z69-cancel-test').exists() or any(DIST.glob('*'+VARIANT+'-startup*')):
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









