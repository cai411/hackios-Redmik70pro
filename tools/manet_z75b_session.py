"""One RAM-only z75 capture, no retries."""
from pathlib import Path
from hashlib import sha256
import runpy
import sys
TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parent
DIST=ROOT/'dist'
VARIANT='var53c37z75b-auto'
VARIANTS={VARIANT:230}
INPUTS=ROOT/'tmp/var53c37z75'
PAYLOAD=DIST/'payload-cpu0x6-var53c37z72-timing.bin'
DIGEST='064191fdf8b0a8e2b054947b13529ce45c86f0490d3a9ad08a96d1de2c5ec3eb'
PIN='e29dcbe76dbcedc0cc664b0207ea4680554683eb25a2a6131b2df1dc7d6f342f'
CLAIM=ROOT/(VARIANT+'-started.txt')
def verify(variant,path):
    if any(DIST.glob('xnu-var53c37z75-auto-startup*')):raise ValueError('previous transcript available')
    if not (ROOT/'z75-reconnect.log').read_text(encoding='utf8',errors='replace').strip().endswith('Android restored on _a'):
        raise ValueError('previous session not recovered')
    if (ROOT/'z75-cancel-test').exists():raise ValueError('cancelled')
    if variant!=VARIANT or path!=PAYLOAD or sha256(path.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unexpected z75 payload')
    if (INPUTS/'verified.sha256').read_text().strip()!=DIGEST:
        raise ValueError('z75 inventory digest')
    if CLAIM.exists() or (ROOT/'z75b-cancel-test').exists() or any(DIST.glob('*'+VARIANT+'-startup*')):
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
