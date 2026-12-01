import unittest,copy,hashlib
import review_b05 as b
class ContextTests(unittest.TestCase):
    def test_derive_ap(self):
        self.assertEqual(b.derive({"auction_start":"N","auction_pbn":["1NT Pass 3NT AP"]}),{"contract":"3NT","declarer":"N"})
    def test_first_bidder(self):
        self.assertEqual(b.derive({"auction_start":"E","auction_pbn":["1H Pass 2H Pass","4H Pass Pass Pass"]}),{"contract":"4H","declarer":"E"})
    def test_doubled(self):
        self.assertEqual(b.derive({"auction_start":"W","auction_pbn":["1S X XX AP"]}),{"contract":"1SXX","declarer":"W"})
    def test_incomplete(self):
        with self.assertRaises(ValueError):b.derive({"auction_start":"N","auction_pbn":["1D +"]})
    def test_conflict(self):
        with self.assertRaisesRegex(ValueError,"explicit tag conflicts"):b.derive({"auction_start":"N","auction_pbn":["1NT AP"],"declarer":"S"})
    def test_no_auction(self):self.assertIsNone(b.derive({"auction_start":None,"auction_pbn":[]}))
    def test_nonascending(self):
        with self.assertRaises(ValueError):b.derive({"auction_start":"N","auction_pbn":["2S 1H AP"]})
    def test_bind(self):
        src="A sample narrative";h=hashlib.sha256(src.encode()).hexdigest()
        row={"id":"t","family":"f","source_id":"test","commentary_private":src,"curation":{"review_queue":b.Q2},"rights_status":"LOCAL_RESEARCH_ONLY","training_eligible":False,"publish_eligible":False,"hands_shdc":{"N":"AKQJT98765432...","E":".AKQJT98765432..","S":"..AKQJT98765432.","W":"...AKQJT98765432"}}
        ev={"id":"t","family":"f","source_commentary_sha256":h,"segments":[{"segment_id":1,"kind":"SOURCE_NARRATIVE","start":0,"end":len(src),"evidence_sha256":h}]}
        context={"id":"t","family":"f","source_record_verified":True,"source_file_sha256":"x","source_context":{"contract":None,"declarer":None},"auction_derived_context":None}
        n={"id":"t","teaching_context":{"contract":"1NT","declarer":"N","suggested_opening_lead":"HA","segment_ids":[1]},"techniques":["ENTRY_MANAGEMENT"],"claims":{k:["claim",[1]] for k in b.b.CLAIM_FIELDS},"objective_scope":"CONDITIONAL_SOURCE_CLAIM","generation_hypothesis":"candidate","review_caveat":"not proved"}
        r=b.bind(n,row,ev,context);self.assertIsNone(r["context"]["source_context"]["contract"]);self.assertFalse(r["solver_verified"]);self.assertEqual(r["teaching_context"]["status"],"SOURCE_TEACHING_SCENARIO_NOT_HISTORICAL_PLAY")
        bad=copy.deepcopy(n);bad["teaching_context"]["suggested_opening_lead"]="SA"
        with self.assertRaisesRegex(ValueError,"lead not held"):b.bind(bad,row,ev,context)
        bad=copy.deepcopy(n);bad["claims"]["goal"][1]=[99]
        with self.assertRaisesRegex(ValueError,"unknown segment"):b.bind(bad,row,ev,context)
        context["auction_derived_context"]={"contract":"3NT","declarer":"N"}
        with self.assertRaisesRegex(ValueError,"scenario conflicts"):b.bind(n,row,ev,context)
if __name__=="__main__":unittest.main()
