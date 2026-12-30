"""Offline tests of the z24 launcher. Never stage a payload or contact a phone."""
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import manet_z24_session as job


class Z24Tests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        kernel = b'manet-c30: CA23 k \nmanet-c30: CA22 k \nmanet-c30: D31 \nmanet-c30: D32 records='
        pins = patch.multiple(job, ROOT=root, DIST=root/'dist', APFS='a'*64,
                              KERNEL=sha256(kernel).hexdigest(),
                              PAYLOAD=sha256(b'payload').hexdigest())
        pins.start()
        self.addCleanup(pins.stop)
        self.inputs = root / 'tmp' / job.IMAGE
        self.inputs.mkdir(parents=True)
        (self.inputs/'verified.sha256').write_text(job.APFS)
        (root/'z24-image.log').write_text('inventory and readback 83917 sha256 '+job.APFS+'\n')
        self.kernel = job.DIST / 'xnu27-var53c37z23' / 'mach.development.bcm2837'
        self.kernel.parent.mkdir(parents=True)
        self.kernel.write_bytes(kernel)
        self.payload = job.DIST / f'payload-cpu0x6-{job.VARIANT}.bin'
        self.payload.write_bytes(b'payload')

    def test_profile(self):
        runner, actual = job.artifacts()
        self.assertEqual(actual, self.payload)
        self.assertEqual(runner['PROFILES'][job.VARIANT], runner['PROFILES']['var53c37z20f-auto'])
        for version, image in [('z20f','z20a7'), ('z21b','z21b'), ('z22','z22'), ('z22a','z22a'), ('z22b','z22b'), ('z22c','z22c'), ('z22d','z22d'), ('z23','z23'), ('z24','z24')]:
            self.assertEqual(runner['input_version']('var53c37'+version+'-auto', startup='fv896'),
                             'var53c37'+image)
        with patch.dict(runner, run=Mock()), patch.object(job, 'checked_runner', return_value=runner):
            job.offline()
            runner['run'].assert_called_once_with(job.VARIANT, actual, '', startup='fv896', verify_only=True)

    def test_incorrect_inputs(self):
        for path in (self.kernel, self.payload, self.inputs/'verified.sha256', job.ROOT/'z24-image.log'):
            with self.subTest(path=path):
                previous = path.read_bytes()
                path.write_bytes(previous+b'x')
                with self.assertRaises(ValueError):
                    job.artifacts()
                path.write_bytes(previous)
        with self.assertRaises(ValueError):
            job.verified_digest(job.ROOT/'tmp/var53c37z23')

    def test_unchanged_kernel_and_isolated_payload(self):
        import manet_z23_session as previous
        self.assertEqual(self.kernel.parent.name, 'xnu27-' + previous.IMAGE)
        self.assertNotEqual(job.RUN, previous.RUN)
        old = job.DIST / f'payload-cpu0x6-{previous.VARIANT}.bin'
        old.write_bytes(self.payload.read_bytes())
        with self.assertRaises(ValueError):
            job.verify_payload(old)
        with patch.object(job, 'PAYLOAD', 'PENDING_Z24'):
            with self.assertRaises(ValueError):
                job.artifacts()
        with patch.object(job, 'APFS', 'PENDING_Z24'):
            with self.assertRaises(ValueError):
                job.artifacts()

    def test_wrong_ram_route_stops_before_device_preflight(self):
        runner = job.checked_runner()
        wrong = self.inputs.with_name('var53c37z23')
        for inputs, startup, stage, suffix in (
            (wrong, 'fv896', False, ''), (self.inputs, 'fv', False, ''),
            (self.inputs, 'fv896', True, ''), (self.inputs, 'fv896', False, 'a'),
        ):
            with self.assertRaisesRegex(ValueError, 'z24 RAM2c'):
                runner['run_image'](job.VARIANT, self.payload, suffix, None, inputs,
                                    startup=startup, stage_only=stage, verify_only=True)

    def test_existing_output_prevents_attempt(self):
        for name in (f'xnu-{job.RUN}.log', f'{job.RUN}.json', f'{job.RUN}.out',
                     f'xnu-{job.RUN}-recovery.log'):
            with self.subTest(name=name):
                output = job.DIST / name
                output.touch()
                with self.assertRaises(FileExistsError):
                    job.check_attempt()
                output.unlink()

    def test_claim(self):
        claim = job.check_attempt()
        cancel = job.ROOT/'z24-cancel-test'
        cancel.touch()
        with self.assertRaises(FileExistsError):
            job.claim_boot(self.payload)
        self.assertFalse(claim.exists())
        cancel.unlink()
        job.claim_boot(self.payload)
        self.assertEqual(claim.read_text().strip(), job.APFS)
        with self.assertRaises(FileExistsError):
            job.claim_boot(self.payload)

    def test_capture_requires_preserved_disconnect(self):
        job.claim_boot(self.payload)
        with self.assertRaises(ValueError):
            job.check_attempt('b')
        (job.DIST/f'{job.RUN}.out').write_text('not a loader failure')
        (job.ROOT/'z24-ram.log').write_text('unknown recovery')
        with self.assertRaises(ValueError):
            job.claim_boot(self.payload,'b')
        self.assertFalse((job.ROOT/'z24-capture-started.txt').exists())

    @patch('manet_launcher.session_lock', return_value=nullcontext())
    @patch('manet_z20a5_session.note')
    def test_interruption(self, note, lock):
        run = Mock(side_effect=RuntimeError('preflight'))
        with patch.object(job, 'artifacts', return_value=({'run': run}, self.payload)):
            with self.assertRaisesRegex(RuntimeError, 'preflight'):
                job.once()
            self.assertFalse(job.check_attempt().exists())
            def after_claim(*args, **kwargs):
                job.claim_boot(self.payload)
                raise RuntimeError('interrupted')
            run.side_effect = after_claim
            with self.assertRaisesRegex(RuntimeError, 'interrupted'):
                job.once()
            with self.assertRaises(FileExistsError):
                job.once()
            self.assertEqual(run.call_count, 2)
            run.assert_called_with(job.VARIANT, self.payload, '', startup='fv896', allow_awake=True)


if __name__ == '__main__':
    unittest.main()
