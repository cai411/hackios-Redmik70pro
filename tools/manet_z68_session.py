"""One RAM-only z68 capture, no retries."""
from pathlib import Path
from hashlib import sha256
import runpy
import sys
TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parent
DIST=ROOT/'dist'
VARIANT='var53c37z68-auto'
VARIANTS={VARIANT:230}
INPUTS=ROOT/'tmp/var53c37z68'
PAYLOAD=DIST/'payload-cpu0x6-var53c37z66-auto.bin'
DIGEST='d67fc3913bd5ead5a4b2d67827753c97d3e0ccff660a31b9ea0e29551cc90687'
PIN='20c565ac7a11759c30c34ab69f74fec8edfe029f321e785aefc1c11796e5cb18'
CLAIM=ROOT/(VARIANT+'-started.txt')
def verify(variant,path):
    if variant!=VARIANT or path!=PAYLOAD or sha256(path.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unexpected z68 payload')
    if (INPUTS/'verified.sha256').read_text().strip()!=DIGEST:
        raise ValueError('z68 inventory digest')
    if CLAIM.exists() or (ROOT/'z68-cancel-test').exists() or any(DIST.glob('*'+VARIANT+'-startup*')):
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









