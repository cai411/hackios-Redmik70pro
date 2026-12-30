"""Dry-run queue tests. No device commands or use of real build outputs."""
import runpy
import unittest
from unittest.mock import Mock, patch
from pathlib import Path
from tempfile import TemporaryDirectory
import manet_z20a5_session as job


class QueueTests(unittest.TestCase):
    def test_profile(self):
        runner = runpy.run_path(str(job.TOOLS/'container-run.py'))
        self.assertEqual(runner['input_version'](job.VARIANT, startup='fv896'), job.INPUT)
        self.assertEqual(runner['PROFILES'][job.VARIANT], runner['PROFILES']['var53c37z20a3-auto'])
        self.assertEqual(runner['PROFILES'][job.VARIANT][0], 345)
        self.assertEqual(runner['SERIAL'], job.SERIAL)

    def test_device_state(self):
        good = ['device','manet','1','_a','mWakefulness=Asleep']
        self.assertTrue(job.idle(Mock(side_effect=good)))
        for index, bad in enumerate(['offline','other','0','_b','mWakefulness=Awake']):
            values = good.copy()
            values[index] = bad
            self.assertFalse(job.idle(Mock(side_effect=values)))

    def test_build_record(self):
        with TemporaryDirectory() as folder, patch.object(job, 'ROOT', Path(folder)), \
                patch.object(job, 'MIGRATION', Path(folder)/'migration'), \
                patch.object(job, 'QUEUE', Path(folder)/'queue'):
            inputs = job.ROOT/'tmp'/job.INPUT
            inputs.mkdir(parents=True)
            (inputs/'verified.sha256').write_text('a'*64)
            job.MIGRATION.write_text('time DONE all three migrations verified | free')
            for digest in ('b'*64,'a'*64):
                job.QUEUE.write_text(f'time DONE offline image SHA256 {digest}. No device access.')
                if digest.startswith('b'):
                    with self.assertRaises(ValueError):
                        job.verified_digest(inputs)
                else:
                    self.assertEqual(job.verified_digest(inputs), digest)
            job.MIGRATION.write_text('time Waiting for dist')
            with self.assertRaises(ValueError):
                job.verified_digest(inputs)

    @patch.object(job, 'note')
    def test_no_repeated_boot(self, note):
        runner = dict(SERIAL=job.SERIAL, input_version=Mock(return_value=job.INPUT),
                      build=Mock(), run=Mock())
        with TemporaryDirectory() as folder, patch.object(job, 'ROOT', Path(folder)), \
                patch.object(job, 'CLAIM', Path(folder)/'claim'), \
                patch.object(job, 'PAYLOAD', job.hashlib.sha256(b'test').hexdigest()), \
                patch.object(job, 'wait_phone') as wait, patch.object(job, 'verified_digest', return_value='digest'):
            (job.ROOT/'dist').mkdir()
            runner['build'].return_value.read_bytes.return_value = b'test'
            runner['run'].side_effect = ValueError('offline failed')
            with self.assertRaises(ValueError):
                job.run_once(runner,'digest')
            wait.assert_not_called()
            self.assertTrue(runner['run'].call_args.kwargs['verify_only'])
            self.assertFalse(job.CLAIM.exists())
            runner['run'].side_effect = [None, RuntimeError('interrupted')]
            with self.assertRaisesRegex(RuntimeError,'interrupted'):
                job.run_once(runner,'digest')
            self.assertFalse(runner['run'].call_args.kwargs['allow_awake'])
            with self.assertRaises(FileExistsError):
                job.run_once(runner,'digest')
            self.assertEqual(runner['run'].call_count,3)
