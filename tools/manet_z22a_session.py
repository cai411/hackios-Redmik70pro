"""Build a pinned z22a payload, verify RAM2c offline, or run the four gestures once."""
from hashlib import sha256
from pathlib import Path
import json
import re
import runpy
import sys

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
DIST = ROOT / 'dist'
IMAGE = 'var53c37z22a'
VARIANT = IMAGE + '-auto'
RUN = VARIANT + '-startup-ram2c-container-t351'
KERNEL = '49b0ed6934cf1c40818183446371c42bafaf960307402a676e19ab33b96c0f38'
PAYLOAD = '2452e7a3e6cefeb97cc159048f65023169e7bc59dd8609c6b8d1121a6645f485'
APFS = 'c1b7ca08980f91fedfe751071c311abb25b150119f9f1e71e52f2d147458e744'
FAILED_USB = ('9baa6037e9908c388809fff9365261119c5226ae05f467bfcb2648b6ccf2a0fe',
              '744051718cde68f6cf65b68c14153d3f9ff8843e74c3fa6082ce4769f4242d50')


def verified_digest(inputs):
    if inputs != ROOT / 'tmp' / IMAGE or not re.fullmatch('[a-f0-9]{64}', APFS):
        raise ValueError('Expected the pinned z22a volume')
    log = (ROOT / 'z22a-image.log').read_text(encoding='utf-8-sig').splitlines()
    if (not log or log[-1] != 'inventory and readback 83917 sha256 ' + APFS or
            (inputs / 'verified.sha256').read_text().strip() != APFS):
        raise ValueError('No matching z22a APFS inventory')
    return APFS


def verify_payload(path):
    if (path != DIST / f'payload-cpu0x6-{VARIANT}.bin' or
            not re.fullmatch('[a-f0-9]{64}', PAYLOAD) or
            sha256(path.read_bytes()).hexdigest() != PAYLOAD):
        raise ValueError('Unexpected z22a kernel payload')


def checked_runner():
    from manet_z20a5_session import SERIAL
    runner = runpy.run_path(str(TOOLS / 'container-run.py'))
    if (runner['SERIAL'] != SERIAL or
            runner['input_version'](VARIANT, startup='fv896') != IMAGE or
            runner['PROFILES'][VARIANT] != runner['PROFILES']['var53c37z20f-auto'] or
            runner['PROFILES'][VARIANT][0] != 345):
        raise ValueError('Unexpected z22a target, image or four-gesture profile')
    if not re.fullmatch('[a-f0-9]{64}', KERNEL):
        raise ValueError('Pin the z22a kernel before building its payload')
    data = (DIST / 'xnu27-var53c37z22' / 'mach.development.bcm2837').read_bytes()
    if sha256(data).hexdigest() != KERNEL:
        raise ValueError('Unexpected z22a kernel')
    for marker in (b'manet-c30: CA22 k ', b'manet-c30: D31 ', b'manet-c30: D32 records='):
        if marker not in data:
            raise ValueError('Missing z22a marker ' + repr(marker))
    return runner


def build_payload():
    # This step can run while the APFS is being built. The runner verifies
    # board hashes, CPU count, A750 deadline and embedded kernel contents.
    path = checked_runner()['build'](VARIANT)
    if not PAYLOAD.startswith('PENDING_'):
        verify_payload(path)


def artifacts():
    runner = checked_runner()
    verified_digest(ROOT / 'tmp' / IMAGE)
    payload = DIST / f'payload-cpu0x6-{VARIANT}.bin'
    verify_payload(payload)
    return runner, payload


def offline():
    runner, payload = artifacts()
    runner['run'](VARIANT, payload, '', startup='fv896', verify_only=True)


def capture(raw, summary):
    from manet_var53c37z20e_log import check
    from manet_z20a5_session import note
    data = raw.read_bytes()
    result = check(data)
    result.update(image_sha256=APFS, payload_sha256=PAYLOAD, kernel_sha256=KERNEL,
                  raw_sha256=sha256(data).hexdigest())
    with summary.open('x') as stream:
        json.dump(result, stream, indent=2)
    desktop = result['desktop_z20e']
    note(str(desktop['retained']))
    note(str(result['cadence_z20a9'].get('phases')))
    return result


def check_attempt(suffix=''):
    attempts = ('','a','b')
    if suffix not in attempts:
        raise ValueError('Unknown transfer')
    claims = [ROOT/f'z22a-{kind}-started.txt' for kind in ('ram','retry','capture')]
    idx = attempts.index(suffix)
    for i in range(idx):
        previous = RUN + attempts[i]
        partial = DIST / f'{previous}.out'
        if (not claims[i].is_file() or claims[i].read_text().strip()!=APFS or
                not partial.is_file() or sha256(partial.read_bytes()).hexdigest()!=FAILED_USB[i] or
                any(DIST.glob(f'xnu-{previous}*.log')) or (DIST/f'{previous}.json').exists()):
            raise ValueError('Require preserved USB failure and no captured log')
    claim = claims[idx]
    name = RUN + suffix
    if any(path.exists() for path in (
            claim, ROOT / 'z22a-cancel-test', DIST / f'xnu-{name}.log',
            DIST / f'{name}.json', DIST / f'{name}.out')):
        raise FileExistsError('z22a already attempted or cancelled')
    return claim


def claim_boot(payload,suffix=''):
    # The runner calls this after APFS, Startup, device and slot preflight.
    # A failed preflight must not consume the one allowed RAM boot.
    verify_payload(payload)
    digest = verified_digest(ROOT / 'tmp' / IMAGE)
    with check_attempt(suffix).open('x') as stream:
        stream.write(digest + '\n')


def once(suffix=''):
    from manet_launcher import session_lock
    from manet_z20a5_session import note
    raw = DIST / f'xnu-{RUN}{suffix}.log'
    summary = DIST / f'{RUN}{suffix}.json'
    with session_lock(DIST / 'launcher'):
        check_attempt(suffix)
        runner, payload = artifacts()
        note('z22a kernel, payload and inventory matched. Verifying RAM2c before boot')
        # The runner validates the complete image, USB identity and Android
        # state and checks recovery on _a. Keep its original error on failure.
        try:
            runner['run'](VARIANT, payload, suffix, startup='fv896', allow_awake=True)
        except Exception:
            if raw.is_file() and raw.stat().st_size:
                try:
                    capture(raw, summary)
                except Exception as error:
                    note('Incomplete z22a capture ' + str(error))
            raise
        note('Android recovery verified on _a')
        if not raw.is_file() or not raw.stat().st_size:
            raise RuntimeError('Missing z22a capture')
        result = capture(raw, summary)
        desktop = result['desktop_z20e']
        if not desktop['all_logged'] or desktop['invalid'] or desktop['bad'] or desktop['failures']:
            raise RuntimeError('Inspect desktop capture')
        if not result['returned_z19'] or not result['verified_z20a7']:
            raise RuntimeError('Inspect independent Metal readback')
        note('Desktop logging and independent Metal checks passed. Assess CA22 separately.')


if __name__ == '__main__':
    if sys.argv[1:] == ['--build-payload']:
        build_payload()
    elif sys.argv[1:] == ['--verify-only']:
        offline()
    elif sys.argv[1:] == ['--once']:
        once()
    elif sys.argv[1:] == ['--retry-transfer']:
        once('a')
    elif sys.argv[1:] == ['--retry-capture']:
        once('b')
    else:
        raise SystemExit('select --build-payload, --verify-only or --once')
