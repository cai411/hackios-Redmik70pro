"""Reuse the pinned z23 kernel for a distinct z24 payload, verify RAM2c offline, or run the four gestures once."""
from hashlib import sha256
from pathlib import Path
import json
import re
import runpy
import sys

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
DIST = ROOT / 'dist'
IMAGE = 'var53c37z24'
VARIANT = IMAGE + '-auto'
RUN = VARIANT + '-startup-ram2c-container-t351'
KERNEL = 'ef61e13aee03def4ba63d441f293a0f09eb4a6ab028f961da276df3c0b710f7c'
PAYLOAD = 'b2dcb637b5de9d21977b841e5fdfeb70c0eff5748f3cdad7bcf0f8e8b4943f1b'
APFS = '2a904a296d625fdb53b9e5af09d6362b53cae54b20b1cbc5e4163d1250b7ddaa'


def verified_digest(inputs):
    if inputs != ROOT / 'tmp' / IMAGE or not re.fullmatch('[a-f0-9]{64}', APFS):
        raise ValueError('Expected the pinned z24 volume')
    log = (ROOT / 'z24-image.log').read_text(encoding='utf-8-sig').splitlines()
    if (not log or log[-1] != 'inventory and readback 83917 sha256 ' + APFS or
            (inputs / 'verified.sha256').read_text().strip() != APFS):
        raise ValueError('No matching z24 APFS inventory')
    return APFS


def verify_payload(path):
    if (path != DIST / f'payload-cpu0x6-{VARIANT}.bin' or
            not re.fullmatch('[a-f0-9]{64}', PAYLOAD) or
            sha256(path.read_bytes()).hexdigest() != PAYLOAD):
        raise ValueError('Unexpected z24 kernel payload')


def checked_runner():
    from manet_z20a5_session import SERIAL
    runner = runpy.run_path(str(TOOLS / 'container-run.py'))
    if (runner['SERIAL'] != SERIAL or
            runner['input_version'](VARIANT, startup='fv896') != IMAGE or
            runner['PROFILES'][VARIANT] != runner['PROFILES']['var53c37z20f-auto'] or
            runner['PROFILES'][VARIANT][0] != 345):
        raise ValueError('Unexpected z24 target, image or four-gesture profile')
    if not re.fullmatch('[a-f0-9]{64}', KERNEL):
        raise ValueError('Pin the z23 kernel before building its payload')
    data = (DIST / 'xnu27-var53c37z23' / 'mach.development.bcm2837').read_bytes()
    if sha256(data).hexdigest() != KERNEL:
        raise ValueError('Unexpected z23 kernel')
    for marker in (b'manet-c30: CA23 k ', b'manet-c30: CA22 k ', b'manet-c30: D31 ', b'manet-c30: D32 records='):
        if marker not in data:
            raise ValueError('Missing z23 marker ' + repr(marker))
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
    if suffix not in ('','b'):
        raise ValueError('Unexpected z24 attempt')
    claim = ROOT / 'z24-ram-started.txt'
    if suffix:
        first = DIST / f'{RUN}.out'
        recovery = ROOT / 'z24-ram.log'
        if (not claim.is_file() or claim.read_text().strip()!=APFS or
                not first.is_file() or sha256(first.read_bytes()).hexdigest() !=
                'a2fb53d7fdf8d450ab99ecb2ae583326430bfcb32de313510b4afeda61af3361' or
                not recovery.is_file() or sha256(recovery.read_bytes()).hexdigest() !=
                '2c14f247d6917096ce18f0a9b14cd85f95d25bd103f9fc4943377acee227af67' or
                any(DIST.glob(f'xnu-{RUN}*.log')) or (DIST/f'{RUN}.json').exists()):
            raise ValueError('Require original loader loss, verified recovery and no capture')
        claim = ROOT / 'z24-capture-started.txt'
    name = RUN+suffix
    if any(path.exists() for path in (
            claim, ROOT / 'z24-cancel-test', DIST / f'xnu-{name}.log',
            DIST / f'{name}.json', DIST / f'{name}.out', DIST / f'xnu-{name}-recovery.log')):
        raise FileExistsError('z24 already attempted or cancelled')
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
        note('z23 kernel, payload and inventory matched. Verifying RAM2c before boot')
        # The runner validates the complete image, USB identity and Android
        # state and checks recovery on _a. Keep its original error on failure.
        try:
            runner['run'](VARIANT, payload, suffix, startup='fv896', allow_awake=True)
        except Exception:
            if raw.is_file() and raw.stat().st_size:
                try:
                    capture(raw, summary)
                except Exception as error:
                    note('Incomplete z24 capture ' + str(error))
            raise
        note('Android recovery verified on _a')
        if not raw.is_file() or not raw.stat().st_size:
            raise RuntimeError('Missing z24 capture')
        result = capture(raw, summary)
        desktop = result['desktop_z20e']
        if not desktop['all_logged'] or desktop['invalid'] or desktop['bad'] or desktop['failures']:
            raise RuntimeError('Inspect desktop capture')
        if not result['returned_z19'] or not result['verified_z20a7']:
            raise RuntimeError('Inspect independent Metal readback')
        note('Desktop logging and independent Metal checks passed. Assess z24 layer adoption separately.')


if __name__ == '__main__':
    if sys.argv[1:] == ['--build-payload']:
        build_payload()
    elif sys.argv[1:] == ['--verify-only']:
        offline()
    elif sys.argv[1:] == ['--once']:
        once()
    elif sys.argv[1:] == ['--capture-after-disconnect']:
        once('b')
    else:
        raise SystemExit('select --build-payload, --verify-only or --once')
