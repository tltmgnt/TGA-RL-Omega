import unittest, tempfile, sqlite3, json
from pathlib import Path
from memory import *
from audit import independent_bound,validrows
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=base.task(5,8,'blocks','train');self.p=Problem(self.t);self.rows=rows_for(self.p)
    def test_rows(self):validrows(self.t,self.rows)
    def test_value_invariant_rows(self):
        t=json.loads(json.dumps(self.t));t['values'].reverse();self.assertEqual(rows_for(Problem(t)),self.rows)
    def test_dual(self):
        c,rr,f=restricted(self.p,self.rows,{0:1});y=solve(c,rr,f,len(self.rows));self.assertEqual(evaluate(c,rr,f,y),independent_bound(self.t,self.rows,{0:1},y))
    def test_negative_dual(self):
        with self.assertRaises(ValueError):evaluate([1],[(0,[0])],0,[-1])
    def test_memory(self):
        with tempfile.TemporaryDirectory() as d:
            db=create_db([self.t],Path(d)/'m.sqlite');self.assertEqual(get(db,self.p,self.rows)['source'],self.t['id']);db.execute('UPDATE witnesses SET digest=?',('bad',))
            with self.assertRaises(ValueError):get(db,self.p,self.rows)
            db.close()
    def test_search(self):
        db=sqlite3.connect(':memory:');r=search(self.t,'root',db,cap=8);self.assertEqual(base.verify(self.t,r['assignment']),r['lower']);self.assertLessEqual(r['lower'],r['upper']);self.assertLessEqual(r['lp'],1);db.close()
if __name__=='__main__':unittest.main()
