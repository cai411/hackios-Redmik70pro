"""Offline cross-checks for the board's exact RAM deadline."""
import unittest,tempfile
from pathlib import Path
from hashlib import sha256
from manet_z18a_profile import verify

class ProfileTests(unittest.TestCase):
    def test_deadline(self):
        with tempfile.TemporaryDirectory() as d:
            for left,right in [(345,345),(285,345),(345,285),(285,285)]:
                pins=[]
                for name,sec in [('manet_a750.h',left),('manet_a750_map.h',right)]:
                    raw=f'if(parse("loader_return_after") && seconds != {sec})return;'.encode()
                    (Path(d)/name).write_bytes(raw)
                    pins.append(sha256(raw).hexdigest())
                if left==right==345:
                    self.assertEqual(verify(d,345,'manet_gpu=2',pins),345)
                    for sec,args in [(285,'manet_gpu=2'),(345,''),(345,'manet_gpu=2 loader_return_after=285')]:
                        with self.assertRaises(ValueError):verify(d,sec,args,pins)
                else:
                    with self.assertRaises(ValueError):verify(d,345,'manet_gpu=2',pins)
