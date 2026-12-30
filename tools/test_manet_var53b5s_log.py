import unittest
from manet_var53b5s_log import diagnose,context_valid,compare,classify,EXPECTED
from manet_var53b5r_log import diagnose as r_diag
from test_manet_var53b5r_log import context_rows
def row(stage,raw=EXPECTED):
    v=sum(1<<i for i,x in enumerate(raw) if x!=0xffffffff)
    m=sum(1<<i for i,x in enumerate(raw) if x!=0xffffffff and x==EXPECTED[i])
    head=f"manet-gpu: b5s stage={stage} expected_reset={int(stage!=0)} observed=1 valid={v:#x} match={m:#x}\n"
    return head+"".join(f"manet-gpu: b5s stage={stage} part={i} raw="+",".join(hex(x) for x in raw[a:b])+"\n" for i,(a,b) in enumerate(((0,6),(6,12),(12,17))))
def full():
    rows=context_rows()
    result=[]
    for line in rows:
        result.append(line)
        if "manet-gpu: b5r stage=" in line:
            i=int(line.split("stage=")[1][0]);result.append(row(i))
    return result
class Config(unittest.TestCase):
    def valid(self,rows):
        text="".join(rows)
        return context_valid(text,diagnose(text)[0],r_diag(text)[0],(True,True,True))
    def test_matches_and_mirrors(self):
        r=full()
        self.assertTrue(self.valid(r*3))
        s=diagnose("".join(r))[0]
        self.assertIn("All sampled",classify(s))
        self.assertEqual(compare(s),[(0,1,0x1ffff,0),(1,2,0x1ffff,0)])
    def test_change_and_invalid(self):
        raw=list(EXPECTED);raw[0]=0xffffffff;raw[1]=1
        s=diagnose(row(0)+row(1,raw)+row(2))[0]
        self.assertEqual(compare(s),[(0,1,0x1fffe,2),(1,2,0x1fffe,2)])
        self.assertIn("Incomplete",classify(s))
    def test_wrong_masks(self):
        s=diagnose(row(0).replace("match=0x1ffff","match=0x1fffe"))[0]
        self.assertNotIn(0,s)
    def test_conflicting_part(self):
        x=row(0);self.assertNotIn(0,diagnose(x+x.splitlines()[1].replace("raw=0x1","raw=0x2")+"\n")[0])
    def test_partial(self):
        self.assertNotIn(0,diagnose("\n".join(row(0).splitlines()[:-1]))[0])
    def test_skip(self):
        self.assertIsNone(diagnose("manet-gpu: b5s stage=1 expected_reset=1 observed=0\n")[0][1])
    def test_split_order(self):
        lines=row(0).splitlines();lines[1],lines[2]=lines[2],lines[1]
        self.assertNotIn(0,diagnose("\n".join(lines))[0])
    def test_duplicate_fields(self):
        self.assertNotIn(0,diagnose(row(0).replace("match=0x1ffff","match=0x1ffff valid=0x1ffff"))[0])
    def test_context_order(self):
        r=full()
        i=next(i for i,x in enumerate(r) if "b5s stage=0" in x)
        r[i-1],r[i]=r[i],r[i-1]
        self.assertFalse(self.valid(r))
    def test_context_missing(self):
        self.assertFalse(self.valid(full()[:-1]))
    def test_bad_reset(self):
        self.assertNotIn(0,diagnose(row(0).replace("expected_reset=0","expected_reset=1"))[0])
    def test_invalid_r(self):
        r=full()
        i=next(i for i,x in enumerate(r) if "b5r stage=0" in x)
        r[i]=r[i].replace("valid=0x3ff","valid=0x3fe").replace("complete=0x3ff","complete=0x3fe").replace("tcs=0x1","tcs=0xffffffff",1)
        self.assertFalse(self.valid(r))
