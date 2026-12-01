import unittest
import bind_semantic_reviews as b
import merge_semantic_reviews as a
import test_semantic_reviews as fixtures

class IncrementalTests(unittest.TestCase):
    def setUp(self):
        f=fixtures.BindingTests();f.setUp()
        self.rows={};self.es={};self.old=[]
        for i in range(21):
            key=str(i);r=dict(f.row,id=key,family="f"+key,source_skill_path="declarer_play/entry_management")
            e=dict(f.ev,id=key,family="f"+key)
            n=list(f.note);n[0]=key
            self.rows[key]=r;self.es[key]=e
            if i<20:self.old.append(b.bind(n,r,e))
            else:self.new=n
    def test_incremental_preserve(self):
        result=a.merge(self.rows,self.es,self.old,[("b02_part01_notes.private.json",[self.new])])
        self.assertEqual(result[:20],self.old)
        self.assertEqual(len(result),21)
        self.assertEqual(result[-1]["batch"],"B02")
        self.assertFalse(result[-1]["solver_verified"])
    def test_duplicate_id(self):
        with self.assertRaisesRegex(ValueError,"duplicate review id"):
            a.merge(self.rows,self.es,self.old,[("b02_part01_notes.private.json",[self.new,self.new])])
    def test_duplicate_family(self):
        self.rows["20"]["family"]=self.es["20"]["family"]="f0"
        with self.assertRaisesRegex(ValueError,"duplicate review family"):
            a.merge(self.rows,self.es,self.old,[("b02_part01_notes.private.json",[self.new])])
    def test_invalid_part(self):
        with self.assertRaises(ValueError):
            a.merge(self.rows,self.es,self.old,[("b03_notes.private.json",[self.new])])
    def test_exclude_nondedicated(self):
        self.rows["20"]["source_skill_path"]="practice_deals/nt"
        with self.assertRaisesRegex(ValueError,"dedicated"):
            a.merge(self.rows,self.es,self.old,[("b02_part01_notes.private.json",[self.new])])
if __name__=="__main__":unittest.main()
