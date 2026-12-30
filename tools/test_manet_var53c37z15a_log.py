import unittest

from manet_var53c37z15a_log import MSG, receipts


def ack(i):
    return (f'manet-c30: ack37 pid=69 raw={26*i} merge=0 drop=0 wake=0 pass={26*i} '
            f'down={i} move={24*i} up={i} fail=0 live=0 late=0 peak_us={10*i}\n')


def hid(i):
    return (f'manet-c30: hid37 raw={26*i} merged=0 wake=0 passed={26*i} '
            f'max=1 late=0 sum={80*i} peak=70\n')


LIVE = ''.join(ack(i) + hid(i) for i in range(1, 5))
TAIL = MSG + '\n'


def copy(i):
    return f'[  {500+i}.123456]: ' + ack(i)


class Receipts(unittest.TestCase):
    def test_raw_line_numbers(self):
        proof = receipts('binary\x0bfragment\x1cdata\r\n' + LIVE.replace('\n', '\r\n'))
        self.assertTrue(proof['verified'])
        self.assertEqual(proof['lines'], [2, 4, 6, 8])

    def test_old_kernel_only(self):
        main = ''.join(hid(i) for i in range(1, 5))
        for start in (1, 4):
            proof = receipts(main + TAIL + ''.join(copy(i) for i in range(start, 5)))
            self.assertFalse(proof['verified'])
            self.assertEqual(proof['primary'], [])
            self.assertEqual(proof['kernel_raw'], list(range(start*26, 105, 26)))

    def test_tail_can_wrap(self):
        for start in range(1, 6):
            tail = ''.join(copy(i) for i in range(start, 5))
            proof = receipts(LIVE + TAIL + 'partial line\n' + tail)
            self.assertTrue(proof['verified'], proof)
            self.assertEqual(proof['kernel_raw'], list(range(26*start, 105, 26)))

    def test_replay_does_not_replace_original(self):
        for i in range(1, 5):
            for marker in (TAIL, '--- kept lines (dtouch, hakios26, exec), again ---\n'):
                text = LIVE.replace(ack(i), '') + marker + ack(i)
                self.assertFalse(receipts(text)['verified'])
            self.assertFalse(receipts(LIVE.replace(ack(i), copy(i)))['verified'])
            self.assertFalse(receipts(LIVE.replace(hid(i), ''))['verified'])

    def test_duplicates_conflicts_and_order(self):
        for bad in (LIVE + ack(4), LIVE + TAIL + copy(3) + copy(2),
                    LIVE + TAIL + copy(4).replace('pid=69', 'pid=7'),
                    LIVE.replace(ack(1), ack(2)), LIVE.replace('pass=78', 'pass=7'),
                    LIVE.replace('peak_us=40', 'peak_us=1'), LIVE.replace('move=24', 'move=2'),
                    LIVE.replace('passed=52', 'passed=51'), LIVE.replace('pid=69', 'pid=3', 1)):
            self.assertFalse(receipts(bad)['verified'])
        for key in ('drop', 'wake', 'merge', 'fail', 'late', 'live'):
            self.assertFalse(receipts(LIVE.replace(key+'=0', key+'=1', 1))['verified'])
