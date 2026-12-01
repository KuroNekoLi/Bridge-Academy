import unittest
import curate_corpus as c
import importer as m

DEAL="N:AKQJT98765432... .AKQJT98765432.. ..AKQJT98765432. ...AKQJT98765432"

def fixture():
    hands,family=m.canonical_deal(DEAL)
    return {"id":"fixture","family":family,"kind":"FULL_DEAL","hands_shdc":hands,
       "source_id":"fixture","source_file_sha256":"hash","material_role":"DECLARER_LESSON",
       "public_context":{"declarer":"S","contract":"3NT","opening_leader":"W","opening_lead":"CA","vulnerability":"All"},
       "commentary_private":"Preserve the entry. Consider a finesse, not a squeeze.",
       "source_skill_path":"declarer_play/entry_management","source_difficulty":"advanced",
       "validation_status":"STRUCTURE_CHECKED","rights_status":"LOCAL_RESEARCH_ONLY",
       "training_eligible":False,"publish_eligible":False}
class CurationTests(unittest.TestCase):
    def test_complete_and_preserve_original(self):
        raw=fixture();row=c.curate(raw,1,"row","hash")
        self.assertEqual(row["curation"]["review_queue"],"Q1_ANNOTATED_COMPLETE")
        self.assertEqual(row["public_context"]["vulnerability"],"Both")
        self.assertEqual(raw["public_context"]["vulnerability"],"All")
        self.assertEqual(row["curation"]["original_row_sha256"],"row")
        self.assertIsNone(row["difficulty"]["coach_level"])
        self.assertFalse(row["training_eligible"])
    def test_topic_vs_mention(self):
        tags={t["id"]:t for t in c.tags_for(fixture())}
        self.assertEqual(tags["ENTRY_MANAGEMENT"]["status"],"SOURCE_TOPIC_UNVERIFIED")
        self.assertEqual(tags["SQUEEZE"]["status"],"MENTION_ONLY_UNVERIFIED")
    def test_missing_context(self):
        r=fixture();r["public_context"]["opening_lead"]=None
        x=c.curate(r,1,"row","hash")
        self.assertEqual(x["curation"]["review_queue"],"Q2_ANNOTATED_INCOMPLETE")
        self.assertIsNone(x["public_context"]["opening_lead"])
    def test_source_mismatch(self):
        self.assertEqual(c.curate(fixture(),1,"row","other")["curation"]["review_queue"],"Q0_QUARANTINE")
    def test_illegal_lead(self):
        r=fixture();r["public_context"]["opening_lead"]="SA"
        self.assertEqual(c.curate(r,1,"row","hash")["curation"]["review_queue"],"Q0_QUARANTINE")
    def test_rights_not_promoted(self):
        r=fixture();r["training_eligible"]=True
        x=c.curate(r,1,"row","hash")
        self.assertIn("RIGHTS_STATE_CHANGED",x["curation"]["issues"])
        self.assertFalse(x["training_eligible"])
    def test_replay_and_legacy_label(self):
        r=fixture();r["material_role"]="ELITE_COMPETITION_REPLAY";r["commentary_private"]=None
        ranks=m.RANKS
        r["recorded_tricks"]=[{"leader":"W","cards":[["W","C"+a],["N","S"+a],["E","H"+a],["S","D"+a]],"winner":"W"} for a in ranks]
        r["recorded_partial"]=[];r["recorded_declarer_tricks"]=0;r["recorded_result"]=0
        r["validation_status"]="RECORDED_PREFIX_REPLAY_CHECKED"
        x=c.curate(r,1,"row","hash")
        self.assertEqual(x["curation"]["replay_status"],"FULL_REPLAY_RECHECKED")
        self.assertEqual(x["curation"]["review_queue"],"Q3_FULL_REPLAY")
        r["recorded_tricks"][0]["winner"]="S"
        self.assertEqual(c.curate(r,1,"row","hash")["curation"]["review_queue"],"Q0_QUARANTINE")
if __name__=="__main__":unittest.main()
