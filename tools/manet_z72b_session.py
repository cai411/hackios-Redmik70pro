"""One RAM-only z72 capture, no retries."""
from pathlib import Path
from hashlib import sha256
import runpy
import sys
TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parent
DIST=ROOT/'dist'
VARIANT='var53c37z72b-auto'
VARIANTS={VARIANT:230}
INPUTS=ROOT/'tmp/var53c37z72'
PAYLOAD=DIST/'payload-cpu0x6-var53c37z72-timing.bin'
DIGEST='107f499cabb3b3d4e36fe1d0e4e5e62d5363e536b254f2050cd6764ddc65fef1'
PIN='e29dcbe76dbcedc0cc664b0207ea4680554683eb25a2a6131b2df1dc7d6f342f'
CLAIM=ROOT/(VARIANT+'-started.txt')
def verify(variant,path):
    previous=DIST/'xnu-var53c37z72-auto-startup-ram2c-container-t236.log'
    prior=previous.read_bytes()
    if b'auto37 stop=0 step=0 reader=1' not in prior or b'auto37 up=' in prior or b'manet-z16k: retired=' in prior:
        raise ValueError('Only replace a missing gesture sample')
    if not (ROOT/'z72-ram.log').read_text(encoding='utf8',errors='replace').strip().endswith('Android restored on _a'):
        raise ValueError('Previous session not recovered')
    if (ROOT/'z72-cancel-test').exists():raise ValueError('cancelled')
    if variant!=VARIANT or path!=PAYLOAD or sha256(path.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unexpected z72 payload')
    if (INPUTS/'verified.sha256').read_text().strip()!=DIGEST:
        raise ValueError('z72 inventory digest')
    if CLAIM.exists() or (ROOT/'z72b-cancel-test').exists() or any(DIST.glob('*'+VARIANT+'-startup*')):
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
