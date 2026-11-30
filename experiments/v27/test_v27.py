import unittest
from refine import *
from audit_v27 import independent_refine
class Tests(unittest.TestCase):
    def test_singleton(self):self.assertEqual(refine([5],[(0,[0])],0,[8*m.S],1)[0],[5*m.S])
    def test_two(self):self.assertEqual(refine([5,3],[(0,[0,1])],0,[0],1)[0],[3*m.S])
    def test_invalid(self):
        with self.assertRaises(ValueError):refine([1],[(0,[0])],0,[-1],1)
    def test_reference(self):
        c=[4,8,3];rr=[(0,[0,1]),(1,[1,2])];y=[0,0];self.assertEqual(refine(c,rr,0,y,4),independent_refine(c,rr,0,y,4)[:2])
    def test_empty(self):self.assertEqual(refine([],[],7,[0],2),([0],[7*m.S]*3))
    def test_dataset(self):self.assertEqual(len({t['id'] for t in dataset()}),57)
if __name__=='__main__':unittest.main()
