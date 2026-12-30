"""One guarded repeat for an empty, safely retired z63 capture."""
from pathlib import Path
from hashlib import sha256
import runpy
import sys
TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parent
DIST=ROOT/'dist'
VARIANT='var53c37z63r-auto'
VARIANTS={VARIANT:230}
INPUTS=ROOT/'tmp/var53c37z63'
PAYLOAD=DIST/'payload-cpu0x6-var53c37z45-auto.bin'
DIGEST='2c8859364b0f3ac470f77e08bf8aa1f079664fe7e8b737481ae2c855d8e39006'
PIN='085dd793f4a2e0b3fda62c708843df12d4bb00c2a57820ef3ec37756a17cbb9a'
CLAIM=ROOT/(VARIANT+'-started.txt')
def verify(variant,path):
    previous=DIST/'xnu-var53c37z63-auto-startup-ram2c-container-t236.log'
    transcript=previous.read_bytes()
    if (sha256(transcript).hexdigest()!='58d680c97fcde630c5641a721a5d1e21f1d133530b8a01f9d738af65757dd14b' or
        b'manet-c30: auto37 stop=0 step=0 ' not in transcript or b'manet-c30: auto37 up=' in transcript or
        b'manet-c30: D32 records=0 lost=0' not in transcript or
        b'Android restored on _a' not in (ROOT/'z63-ram.log').read_bytes() or
        (ROOT/'var53c37z63-auto-started.txt').read_text().splitlines()!=[DIGEST,PIN] or
        (ROOT/'z63r-cancel-test').exists()):
        raise ValueError('Need the original empty z63 run and Android recovery')
    if variant!=VARIANT or path!=PAYLOAD or sha256(path.read_bytes()).hexdigest()!=PIN:
        raise ValueError('Unexpected z63 payload')
    if (INPUTS/'verified.sha256').read_text().strip()!=DIGEST:
        raise ValueError('z63 inventory digest')
    if CLAIM.exists() or (ROOT/'z63-cancel-test').exists() or any(DIST.glob('*'+VARIANT+'-startup*')):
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









