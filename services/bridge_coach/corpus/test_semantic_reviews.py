import copy,unittest
import importer as m
import bind_semantic_reviews as b

class BindingTests(unittest.TestCase):
    def setUp(self):
        text="Source goal and strategy."
        self.row={"id":"x","family":"f","rights_status":"LOCAL_RESEARCH_ONLY","training_eligible":False,"publish_eligible":False,
          "curation":{"review_queue":"Q1_ANNOTATED_COMPLETE"},"commentary_private":text,"source_id":"example","public_context":{"contract":"3NT","declarer":"S","opening_lead":"H2"}}
        self.ev={"id":"x","family":"f","source_commentary_sha256":m.digest(text.encode()),"segments":[{"kind":"SOURCE_NARRATIVE","segment_id":1,"start":0,"end":len(text),"evidence_sha256":m.digest(text.encode())}]}
        self.note=["x",["TIMING"],"goal",[1],"strategy",[1],"condition",[1],"mistake",[1],"design","CONDITIONAL_SOURCE_CLAIM","not verified"]
    def test_bind(self):
        r=b.bind(self.note,self.row,self.ev)
        self.assertEqual(len(r["claims"]),4)
        self.assertEqual(r["claims"]["goal"]["evidence"][0]["segment_id"],1)
        self.assertFalse(r["solver_verified"])
        self.assertFalse(r["training_eligible"])
        self.assertEqual(r["generation_hypothesis"]["status"],"ORIGINAL_DESIGN_HYPOTHESIS_NOT_VALIDATED")
    def test_nonexistent_evidence(self):
        self.note[3]=[999]
        with self.assertRaises(ValueError):b.bind(self.note,self.row,self.ev)
    def test_script_not_evidence(self):
        self.ev["segments"][0]["kind"]="INTERACTIVE_DIRECTIVE"
        with self.assertRaises(ValueError):b.bind(self.note,self.row,self.ev)
    def test_changed_source(self):
        self.row["commentary_private"]+="!"
        with self.assertRaises(ValueError):b.bind(self.note,self.row,self.ev)
    def test_rights_gate(self):
        self.row["training_eligible"]=True
        with self.assertRaises(ValueError):b.bind(self.note,self.row,self.ev)
    def test_missing_claim(self):
        self.note[8]=""
        with self.assertRaises(ValueError):b.bind(self.note,self.row,self.ev)
    def test_hypothesis_not_verified(self):
        self.note[11]="PROVEN"
        with self.assertRaises(ValueError):b.bind(self.note,self.row,self.ev)
if __name__=="__main__":unittest.main()
