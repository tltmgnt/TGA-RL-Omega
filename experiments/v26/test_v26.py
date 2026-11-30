import unittest
from experiment import *
from audit_v26 import replay
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=base.task(987,8,'dense','test');self.p=Problem(self.t);self.rows=m.rows_for(self.p);torch.manual_seed(11);self.net=Net()
    def test_equivariance(self):
        A,c=graph_data(self.p,self.rows);rp=torch.arange(len(A)-1,-1,-1);vp=torch.arange(len(c)-1,-1,-1);torch.testing.assert_close(self.net(A[rp][:,vp],c[vp]),self.net(A,c)[rp])
    def test_dual(self):
        y=predict(self.net,self.p,self.rows);c,rr,f=m.restricted(self.p,self.rows,{});self.assertEqual(m.evaluate(c,rr,f,y),independent_bound(self.t,self.rows,{},y))
    def test_replay(self):
        r=search(self.t,'neural',self.net);self.assertGreater(replay(self.t,dict(method='neural',**json.loads(json.dumps(r))),self.net,{}),0)
    def test_invalid_dual(self):
        with self.assertRaises(ValueError):m.evaluate([1],[(0,[0])],0,[-1])
    def test_gradient(self):
        A,c=graph_data(self.p,self.rows);y=self.net(A,c);loss=y.sum()+F.relu(c-A.T@y).sum();loss.backward();self.assertTrue(all(p.grad is not None and torch.isfinite(p.grad).all() for p in self.net.parameters()))
    def test_splits(self):
        d=dataset();self.assertEqual(len({t['id'] for t in d}),57);self.assertEqual(len({m.topology(t) for t in d}),57)
if __name__=='__main__':unittest.main()
