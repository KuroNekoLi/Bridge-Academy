import unittest
import bind_semantic_reviews as b
import merge_b04_reviews as a
import test_semantic_reviews as fixtures
class B04Tests(unittest.TestCase):
    def setUp(self):
        f=fixtures.BindingTests();f.setUp()
        self.rows={};self.es={};self.old=[]
        for i in range(201):
            key=str(i);r=dict(f.row,id=key,family="f"+key,source_skill_path="practice_deals/mixed",material_role="GENERAL_PRACTICE_WITH_PLAY")
            e=dict(f.ev,id=key,family="f"+key);n=list(f.note);n[0]=key
            self.rows[key]=r;self.es[key]=e
            if i<200:self.old.append(b.bind(n,r,e))
            else:self.new=n
    def merge(self,notes):
        return a.merge(self.rows,self.es,self.old,[("b04_part01_notes.private.json",notes)])
    def test_preserve(self):
        r=self.merge([self.new]);self.assertEqual(r[:200],self.old);self.assertEqual(r[-1]["batch"],"B04")
        self.assertEqual(r[-1]["source_review_kind"],"PEDAGOGICAL_SOURCE_INTERPRETATION")
    def test_historical(self):
        for role in a.HISTORICAL:
            self.rows["200"]["material_role"]=role
            r=self.merge([self.new])[-1]
            self.assertIsNone(r["historical_play_is_optimal"]);self.assertFalse(r["independent_strategy_proof"])
            self.assertFalse(r["solver_verified"]);self.assertFalse(r["training_eligible"]);self.assertFalse(r["publish_eligible"])
            self.assertTrue(all(c["status"]=="HISTORICAL_COMMENTARY_INTERPRETATION_REQUIRES_VALIDATION" for c in r["claims"].values()))
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"duplicate review id"):self.merge([self.new,self.new])
    def test_family(self):
        self.rows["200"]["family"]=self.es["200"]["family"]="f0"
        with self.assertRaisesRegex(ValueError,"duplicate review family"):self.merge([self.new])
    def test_role(self):
        self.rows["200"]["material_role"]="RAW_DEAL"
        with self.assertRaisesRegex(ValueError,"role out of scope"):self.merge([self.new])
    def test_rights(self):
        self.rows["200"]["training_eligible"]=True
        with self.assertRaises(ValueError):self.merge([self.new])
    def test_triage(self):
        self.rows["200"]["material_role"]="ANNOTATED_ELITE_COMPETITION"
        item={"id":"200","reason":"No play evidence","segment_ids":[1],"status":"NEEDS_PLAY_EVIDENCE_NOT_REVIEWED"}
        self.assertEqual(a.validate_triage(self.rows,self.es,set(),[item]),1)
        with self.assertRaises(ValueError):a.validate_triage(self.rows,self.es,{"200"},[item])
        with self.assertRaises(ValueError):a.validate_triage(self.rows,self.es,set(),[item,item])
        with self.assertRaises(ValueError):a.validate_triage(self.rows,self.es,set(),[dict(item,segment_ids=[999])])
if __name__=="__main__":unittest.main()

