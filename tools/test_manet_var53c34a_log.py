import unittest
from manet_var53c34a_log import splits

class SplitTest(unittest.TestCase):
    def test_jobs(self):
        plans={1:dict(mode=3,workers=4),2:dict(mode=0,workers=4)}
        row='manet-c30: chunks=1 cursor=132 split=50,0,40,38,0,0,0,0'
        self.assertEqual(splits(row,plans)[1][:4],[50,0,40,38])
        for bad in ('',row+'\n'+row,row.replace('132','133'),row.replace('50','49'),
                    row.replace('38,0','37,1'),row.replace('chunks=1','chunks=2')):
            self.assertIsNone(splits(bad,plans))
