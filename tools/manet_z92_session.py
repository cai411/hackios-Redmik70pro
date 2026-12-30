"""One RAM-only z92 capture, no retries."""
from pathlib import Path
from hashlib import sha256
import runpy
import sys
TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parent
DIST=ROOT/'dist'
VARIANT='var53c37z92-auto'
VARIANTS={VARIANT:230}
INPUTS=ROOT/'tmp/var53c37z92'
PAYLOAD=DIST/'payload-cpu0x6-var53c37z72-timing.bin'
DIGEST='4200fae73a487a8378a21b7d172729dc507775ac003c967af2f8747d5dbb1a89'
PIN='e29dcbe76dbcedc0cc664b0207ea4680554683eb25a2a6131b2df1dc7d6f342f'
CLAIM=ROOT/(VARIANT+'-started.txt')
def verify(variant,path):
    if variant!=VARIANT or path!=PAYLOAD or sha256(path.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unexpected z92 payload')
    if (INPUTS/'verified.sha256').read_text().strip()!=DIGEST:
        raise ValueError('z92 inventory digest')
    if CLAIM.exists() or (ROOT/'z92-cancel-test').exists() or any(DIST.glob('*'+VARIANT+'-startup*')):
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
def run(*,offline):
    verify(VARIANT,PAYLOAD)
    runpy.run_path(str(TOOLS/'container-run.py'))['run_image'](
        VARIANT,PAYLOAD,'',INPUTS/'system.apfs',INPUTS,startup='fv896',allow_awake=True,
        verify_only=offline,hash_progress=report_digest)

if __name__=='__main__':
    if sys.argv[1:]==['--verify-only']:
        run(offline=True)
    elif sys.argv[1:]==['--once']:
        from manet_launcher import session_lock
        with session_lock(DIST/'launcher'):
            run(offline=False)
    else:raise SystemExit('requires --verify-only or --once')
