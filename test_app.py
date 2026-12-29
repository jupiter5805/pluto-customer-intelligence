import unittest
from app import snapshot,history,evaluate,classify,DAY
from common import example,pd,COLS

class Retention(unittest.TestCase):
    def test_window(self):
        t=pd.Timestamp('2025-01-01')
        d=pd.DataFrame([[t+DAY*i,'abc',1,10] for i in (-365,-1,-1,1)],columns=COLS)
        self.assertEqual(snapshot(d,t).iloc[0].tolist(),[1,1,20])
    def test_labels(self):
        t=pd.Timestamp('2025-01-01')
        d=pd.DataFrame([[t+DAY*i,'abc',1,10] for i in (-364,-1,90)],columns=COLS)
        self.assertEqual(history(d,t+90*DAY).inactive.tolist(),[0])
        self.assertEqual(history(d.iloc[:2],t+90*DAY).inactive.tolist(),[1])
    def test_small(self):
        x=example()
        x=x[x.customer.isin(x.customer.unique()[:10])]
        t=pd.Timestamp('2025-12-31')
        current=snapshot(x,t)
        self.assertIsNone(evaluate(history(x,t),current)[2])
        self.assertEqual(set(classify(current)),{'Unclustered'})
    def test_pilot(self):
        d=example()
        t=pd.Timestamp('2025-12-31')
        x=snapshot(d,t)
        h=history(d,t)
        self.assertEqual(h.as_of.max()+90*DAY,t)
        note,s,p=evaluate(h,x)
        self.assertTrue(((p>=0)&(p<=1)).all())
        self.assertEqual(len(p),len(x))
        self.assertEqual(len(set(classify(x))),3)
