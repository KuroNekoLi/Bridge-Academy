import copy,unittest
import audit_b04_replay as a
import bind_b04_recovery as b
def fixture():
    hands={s:".".join(a.RANKS if i==j else "" for i in range(4)) for j,s in enumerate(a.SEATS)}
    # N all spades, E hearts, S diamonds, W clubs. East leads hearts in NT.
    p={"contract":"1NT","declarer":"N","opening_leader":"E","opening_lead":"H2","auction_start":"N","auction_pbn":["1NT Pass Pass Pass"]}
    tricks=[{"leader":"E","cards":[["E","H"+r],["S","D"+r],["W","C"+r],["N","S"+r]],"winner":"E"} for r in a.RANKS]
    return {"id":"t","source_id":"test","source_file_sha256":"x","hands_shdc":hands,"public_context":p,"recorded_tricks":tricks,"recorded_partial":[],"recorded_result":0,"recorded_declarer_tricks":0,"full_replay":True}
class ReplayTests(unittest.TestCase):
    def test_full(self):self.assertEqual(a.audit(fixture())["status"],"FULL_REPLAY_LEGAL_RESULT_MATCH")
    def test_wrong_winner(self):
        r=fixture();r["recorded_tricks"][0]["winner"]="N"
        with self.assertRaisesRegex(ValueError,"winner mismatch"):a.audit(r)
    def test_wrong_card(self):
        r=fixture();r["recorded_tricks"][0]["cards"][0][1]="S2"
        with self.assertRaisesRegex(ValueError,"card not held"):a.audit(r)
    def test_duplicate(self):
        r=fixture();r["recorded_tricks"][1]["cards"][0][1]="H2"
        with self.assertRaises(ValueError):a.audit(r)
    def test_revoke(self):
        # At opening H2 S follows off suit legally; swap a heart into S to create revoke.
        r=fixture();r["hands_shdc"]["E"]=".23456789TJQK.A.";r["hands_shdc"]["S"]=".A.23456789TJQK."
        with self.assertRaisesRegex(ValueError,"revoke"):a.audit(r)
    def test_result_bounds(self):
        r=fixture();r["recorded_result"]=1
        with self.assertRaisesRegex(ValueError,"result outside"):a.audit(r)
    def test_prefix(self):
        r=fixture();r["recorded_tricks"]=r["recorded_tricks"][:2];r["full_replay"]=False;r["recorded_result"]=4
        self.assertEqual(a.audit(r)["status"],"LEGAL_PREFIX_RESULT_COMPATIBLE")
    def test_auction(self):
        p=fixture()["public_context"];a.auction_check(p);p["declarer"]="S"
        with self.assertRaisesRegex(ValueError,"auction contract/declarer mismatch"):a.auction_check(p)
    def test_auction_double(self):
        p={"contract":"2SX","declarer":"N","auction_start":"N","auction_pbn":["1S 2H 2S X Pass Pass Pass"]};a.auction_check(p);p["auction_pbn"]=["1S Pass 2S Pass X Pass Pass Pass"]
        with self.assertRaisesRegex(ValueError,"illegal double"):a.auction_check(p)
    def test_anchor(self):
        r=fixture();audit=a.audit(r);audit.update(source_file_hash_verified=True,auction_verified=True);r["play_sha256"]=audit["play_sha256"]
        note={"id":"t","anchors":[[1,"S","D2"],[2,"N","S3"]],"status":"HISTORICAL_DECISION_CANDIDATE","observation_zh_TW":"observed","research_hypothesis_zh_TW":"hypothesis","limit_zh_TW":"limit"}
        result=b.bind(note,r,audit,{"id":"t"});self.assertFalse(result["solver_verified"]);self.assertIsNone(result["historical_play_is_optimal"])
        note["anchors"][0][2]="D3"
        with self.assertRaisesRegex(ValueError,"anchor card"):b.bind(note,r,audit,{"id":"t"})
if __name__=="__main__":unittest.main()
