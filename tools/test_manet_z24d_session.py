"""Check local diagnostic routing without initiating a device session."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import manet_z24d_session as job

class Diagnostic(unittest.TestCase):
    def test_routes(self):
        runner=job.original.checked_runner()
        inputs=job.ROOT/'tmp'/job.original.IMAGE
        for variant,seconds in job.VARIANTS.items():
            self.assertTrue(job.name_for(variant).endswith('-t'+str(seconds+6)))
            for suffix,mode,stage,image in [('x','fv896',False,'system.apfs'),
                    ('','fv',False,'system.apfs'),('','fv896',True,'system.apfs'),
                    ('','fv896',False,'wrong.apfs')]:
                with self.assertRaisesRegex(ValueError,'isolated'):
                    runner['run_image'](variant,None,suffix,inputs/image,inputs,
                        startup=mode,stage_only=stage,verify_only=True)

    def test_claims(self):
        with TemporaryDirectory() as directory:
            root=Path(directory)
            with patch.multiple(job,ROOT=root,DIST=root):
                v,e,_=job.VARIANTS
                job.check_attempt(v).touch()
                with self.assertRaises(FileExistsError):job.check_attempt(v)
                self.assertFalse(job.check_attempt(e).exists())
                (root/'z24-cancel-test').touch()
                with self.assertRaises(FileExistsError):job.check_attempt(e)

    def test_wrong_payload(self):
        for v in job.VARIANTS:
            with self.assertRaises(ValueError):job.verify(v,Path('wrong.bin'))
