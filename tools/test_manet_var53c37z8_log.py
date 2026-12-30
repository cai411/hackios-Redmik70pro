import struct
import unittest
import runpy
from pathlib import Path

from manet_var53c37z8_log import check, queue_evidence


def sample(handles=(41, 63, 88), suspends=(5, 6), faults=(0, 0), output_bits=36):
    def response(method, *words):
        data = struct.pack('<' + 'I'*len(words), *words)
        return f'manet-z8: method={method} bytes={len(data)} data={data.hex() or "-"}'

    def split(n):
        return n & 0xffffffff, n >> 32

    rows = []
    for i, h in enumerate(handles[:2]):
        rows.extend([
            f'manet-z8: round={i+1} open=0 probe=0',
            response(1, 2, 39, output_bits, 0, 0, 0),
            response(15, 0x43051401, 0x300000, 0x1000000, 0, 0xfffff000, 0x1ffff,
                     0, 1, 0x200000, 0, 0, 0, 0, 4, 0, 0),
            f'manet-z8k: create={h}',
            response(11, *split(h)),
            response(8, *split(faults[i]), *split(suspends[i])),
            f'manet-z8k: retire={h} auto=0',
            response(12),
            f'manet-z8: round={i+1} close=0',
        ])
    h = handles[2]
    rows += [f'manet-z8k: create={h}', f'manet-z8k: retire={h} auto=1',
             f'manet-z8: cleanup={h} close=0']
    return '\n'.join(rows) + '\n'


class TestQueue(unittest.TestCase):
    def test_backend_replay_pair(self):
        replay = runpy.run_path(str(Path(__file__).with_name("manet-var53c37z8-replay.py")))
        a,b = replay["both_rounds"](sample())
        self.assertEqual(a,replay["first_round"](sample()))
        self.assertEqual((len(a),len(b)),(112,112))
        self.assertEqual(struct.unpack_from('<3Q',a,88),(41,0,5))
        self.assertEqual(struct.unpack_from('<3Q',b,88),(63,0,6))
        for old,new in [('auto=1','auto=0'),('round=2 close=0','round=2 close=1'),
                        ('cleanup=88','cleanup=41'),('round=1 close=0','')]:
            with self.assertRaises(ValueError):
                replay["both_rounds"](sample().replace(old,new))

    def test_isolated(self):
        d = check(sample())
        self.assertTrue(d['verified_z8'])
        self.assertFalse(d['discovery_z7']['verified'])
        self.assertFalse(d['verified_z5a'])
        self.assertFalse(d['metal_z6']['default_device'])
        self.assertEqual(d['queue_z8']['rounds'][1], dict(handle=63, faults=0, suspends=6))

    def test_u64(self):
        s = sample(handles=(2**64-2, 2**32+1, 1), suspends=(2**33, 2**33))
        self.assertTrue(queue_evidence(s)['verified'])
        for handles in ((0,2,3), (1,1,3), (1,2,1), (1,2,2**64-1), (1,2,2**64)):
            self.assertFalse(queue_evidence(sample(handles=handles))['verified'])

    def test_status_and_abi(self):
        for s in (sample(faults=(0,2**32)), sample(suspends=(2**32,3)),
                  sample(output_bits=40), sample(faults=(1,0))):
            self.assertFalse(queue_evidence(s)['verified'])

    def test_order_payload_and_cleanup(self):
        s = sample()
        for old,new in [('open=0','open=1'), ('probe=0','probe=e00002c2'),
                        ('bytes=24','bytes=23'), ('data=0200','data=0002'),
                        ('data=01140543','data=010a0543'), ('method=11','method=8'),
                        ('bytes=8 data=29','bytes=8 data=2'), ('data=-','data=00'),
                        ('retire=63','retire=41'), ('cleanup=88','cleanup=9'),
                        ('auto=1','auto=0'), ('close=0','close=1')]:
            with self.subTest(old=old):
                self.assertIn(old, s)
                self.assertFalse(queue_evidence(s.replace(old,new,1))['verified'])
        rows = s.splitlines()
        for i in range(len(rows)):
            self.assertFalse(queue_evidence('\n'.join(rows[:i]+rows[i+1:]))['verified'])
        rows[4], rows[5] = rows[5], rows[4]
        self.assertFalse(queue_evidence('\n'.join(rows))['verified'])

    def test_replay(self):
        s = sample()
        replay = ''.join('[  123.012345]: ' + row + '\n' for row in s.splitlines()
                         if row.startswith('manet-z8k:'))
        self.assertTrue(queue_evidence(s+replay)['verified'])
        self.assertFalse(queue_evidence(s+replay.replace('auto=1','auto=0'))['verified'])
        self.assertFalse(queue_evidence(s+'manet-z8k: retire=88 auto=1')['verified'])
