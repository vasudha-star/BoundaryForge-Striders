import unittest
from boundaryforge.grammar import Transform, discover
from boundaryforge.providers import demo_source
from boundaryforge.witnesses import page, pool
from pathlib import Path

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.rows=[{'brand':'X','price':4},{'brand':'Y','price':2},{'brand':'X','price':1},{'brand':'Z','price':2}]
    def test_exclusion(self):
        self.assertEqual(Transform('select','brand').apply(self.rows,['X']),[self.rows[1],self.rows[3]])
    def test_stable_sort(self):
        self.assertEqual(Transform('order','price').apply(self.rows,'asc'),[self.rows[2],self.rows[1],self.rows[3],self.rows[0]])
    def test_first_occurrence(self):
        self.assertEqual(Transform('deduplicate','brand').apply(self.rows,True),[self.rows[0],self.rows[1],self.rows[3]])
    def test_composition(self):
        f=next(f for f in discover({'brand':'str','price':'int'}) if f.name=='order_price__unique_brand')
        self.assertEqual(f.apply(self.rows,{'order_price':'asc','unique_brand':True}),[self.rows[2],self.rows[1],self.rows[3]])
    def test_existing_option_not_regenerated(self):
        self.assertNotIn('exclude_brand',[f.name for f in discover({'brand':'str'},['exclude_brand'])])
    def test_invalid_schema(self):
        with self.assertRaises(ValueError): Transform('order','unknown').validate({'brand':'str'})
    def test_pagination(self): self.assertEqual(page(self.rows,1,2),self.rows[1:3])
    def test_seed(self): self.assertEqual(pool({'brand':'str'},4),pool({'brand':'str'},4))
    def test_demo_source(self):
        f=next(f for f in discover({'brand':'str'}) if f.name=='exclude_brand')
        text=demo_source((Path(__file__).resolve().parents[1]/'demo_repo/catalog.py').read_text(),f)
        ns={}; exec(text,ns); self.assertEqual(ns['search']([{'title':'Tea','brand':'A'}],exclude_brand=['A']),[])
    def test_no_mutation(self):
        copy=list(self.rows); Transform('order','price').apply(self.rows,'asc'); self.assertEqual(self.rows,copy)
if __name__=='__main__': unittest.main()
