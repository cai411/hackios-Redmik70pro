import io
from pathlib import Path
import runpy
import tempfile
import threading
import unittest

ROOT=Path(__file__).resolve().parents[1]
stage=runpy.run_path(str(ROOT/'tools/var49t-liveact.py'))['stage_buffered']

class BufferTests(unittest.TestCase):
    def test_transfer(self):
        caller=threading.get_ident()
        for length in (1, 61, 62, 63, 9*62-7, 10*62):
            with self.subTest(length=length), tempfile.TemporaryDirectory(dir=ROOT/'dist') as work:
                data=bytes(i%251 for i in range(length))
                calls=[]
                sent=bytearray()
                notes=[]
                def send(cmd,*args,**kw):
                    self.assertEqual(threading.get_ident(),caller)
                    calls.append(cmd)
                    if cmd=='stage':
                        row=args[0].read_bytes()
                        self.assertEqual(row,data[len(sent):len(sent)+62])
                        sent.extend(row)
                    else:self.assertEqual(args,('ramdisk','append'))
                stage(io.BytesIO(data),len(data),work,send,notes.append,62)
                self.assertEqual(sent,data)
                self.assertEqual(calls,['stage']+['oem','stage']*((length-1)//62))
                self.assertEqual(notes[-1],f'RAM image bytes {length}/{length}')
                self.assertLessEqual(len(list(Path(work).iterdir())),2)

    def test_error(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'dist') as work:
            calls=[]
            def fail(*args,**kw):
                calls.append(args[0])
                raise IOError()
            with self.assertRaises(IOError):
                stage(io.BytesIO(bytes(100)),100,work,fail,print,10)
            self.assertEqual(calls,['stage'])
            with self.assertRaises(EOFError):
                stage(io.BytesIO(bytes(9)),10,work,fail,print,10)
            self.assertEqual(calls,['stage'])
