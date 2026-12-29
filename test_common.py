import unittest,tempfile
from pathlib import Path
from openpyxl import Workbook
from common import pd,read,save,table

class Ledger(unittest.TestCase):
    def test_filter(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'ledger.xlsx'
            book=Workbook()
            s=book.active
            s.append(['DATE','Sr #','DESCRIPTION','CAT','Qty','RATE','DUE'])
            for date,label in [('2025-02-01','C.sales'),('2025-02-02','return'),('2025-02-03','income'),(None,'sales'),('2026-01-01','sales')]:
                s.append([date,None,'bag',label,50,2,100])
            book.save(f)
            x,r=read(f,pd.Timestamp('2025-12-31'))
            self.assertEqual((len(x),len(r),x.amount.sum()),(1,4,100))
    def test_csv(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'data.csv'
            f.write_text('date,customer,units,amount\n2025-01-01,004,15,50\n2025-01-02,B,0,90\n')
            x,_=read(f,pd.Timestamp('2025-12-31'))
            self.assertEqual(x.customer.tolist(),['004'])
    def test_safe_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'out.csv'
            x=pd.DataFrame({'customer':['=1+1','<script>']})
            save(x,p)
            self.assertIn("'=1+1",p.read_text())
            self.assertNotIn('<script>',table(x))
