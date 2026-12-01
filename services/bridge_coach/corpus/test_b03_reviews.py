import unittest
import bind_semantic_reviews as b
import merge_b03_reviews as a
import test_semantic_reviews as fixtures
class B03Tests(unittest.TestCase):
    def setUp(self):
        f=fixtures.BindingTests();f.setUp()
        self.rows={};self.es={};self.old=[]
        for i in range(101):
            key=str(i);r=dict(f.row,id=key,family="f"+key,source_skill_path="practice_deals/mixed",material_role="GENERAL_PRACTICE_WITH_PLAY")
            e=dict(f.ev,id=key,family="f"+key);n=list(f.note);n[0]=key
            self.rows[key]=r;self.es[key]=e
            if i<100:self.old.append(b.bind(n,r,e))
            else:self.new=n
    def merge(self,notes):
        return a.merge(self.rows,self.es,self.old,[("b03_part01_notes.private.json",notes)])
    def test_mixed_case(self):
        r=self.merge([self.new]);self.assertEqual(r[:100],self.old);self.assertEqual(r[-1]["batch"],"B03");self.assertFalse(r[-1]["solver_verified"])
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"duplicate review id"):self.merge([self.new,self.new])
    def test_role(self):
        self.rows["100"]["material_role"]="ANNOTATED_ELITE_COMPETITION"
        with self.assertRaisesRegex(ValueError,"role out of scope"):self.merge([self.new])
    def test_family(self):
        self.rows["100"]["family"]=self.es["100"]["family"]="f0"
        with self.assertRaisesRegex(ValueError,"duplicate review family"):self.merge([self.new])
    def test_rights(self):
        self.rows["100"]["training_eligible"]=True
        with self.assertRaises(ValueError):self.merge([self.new])
if __name__=="__main__":unittest.main()
