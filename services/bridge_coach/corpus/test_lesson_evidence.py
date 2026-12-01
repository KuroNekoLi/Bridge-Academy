import unittest
import extract_lesson_evidence as e
import importer as m

def fixture(text):
    return {"id":"fixture","family":"f","source_id":"baker-bridge",
       "commentary_private":text,"public_context":{"contract":"6NT","declarer":"S","opening_leader":"W","opening_lead":"H2"},
       "material_role":"DECLARER_LESSON","curation":{"review_queue":"Q1_ANNOTATED_COMPLETE"},
       "technique_candidates":[],"rights_status":"LOCAL_RESEARCH_ONLY"}
class EvidenceTests(unittest.TestCase):
    def test_coverage_and_escape(self):
        text="  Lead a heart.\n\n[PLAY N:SA,S:SK]\n\n<br>Win the trick.\\n\n\\n  "
        r=e.extract(fixture(text))
        for seg in r["segments"]:
            self.assertEqual(m.digest(text[seg["start"]:seg["end"]].encode()),seg["evidence_sha256"])
        self.assertTrue(r["candidate_sections"]["STRATEGY_CANDIDATE"])
        self.assertFalse(r["solver_verified"])
    def test_script_card_extraction(self):
        r=e.extract(fixture("[PLAY N:SA,S:H10]\n[choose-card DQ]\n[rotate E]\n[reset]"))
        a=r["script_candidates"]
        self.assertEqual(a[0]["seat_card_mentions"],[{"seat":"N","card":"SA"},{"seat":"S","card":"HT"}])
        self.assertEqual(a[1]["card_mentions"],["DQ"])
        self.assertEqual(a[2]["command"],"rotate")
        self.assertEqual(a[3]["command"],"reset")
        self.assertFalse(r["candidate_sections"]["STRATEGY_CANDIDATE"])
        self.assertIsNone(r["solution_policy"])
    def test_conditional_warning_not_solution(self):
        r=e.extract(fixture("Do not finesse if the suit breaks 3-1."))
        for k in ("STRATEGY_CANDIDATE","CONDITION_CANDIDATE","ERROR_WARNING_CANDIDATE"):
            self.assertTrue(r["candidate_sections"][k])
        self.assertFalse(r["expert_reviewed"])
    def test_context_mentions_no_repair(self):
        r=e.extract(fixture(r"6NT by South. West leads the \H2. East plays 4\S."))
        self.assertEqual(len(r["context_mentions"]["contract_declarer_mentions"]),2)
        self.assertIn("MULTIPLE_CONTRACT_MENTIONS",r["review_flags"])
        self.assertEqual(r["context_mentions"]["lead_mentions"][0]["card"],"H2")
    def test_context_conflict(self):
        r=e.extract(fixture("3NT by East. North leads SA."))
        self.assertIn("CONTRACT_MENTION_MISMATCH",r["review_flags"])
        self.assertIn("LEAD_MENTION_MISMATCH",r["review_flags"])
    def test_historical_not_optimal(self):
        row=fixture("West played well. South went down.")
        row["material_role"]="ANNOTATED_ELITE_COMPETITION"
        r=e.extract(row)
        self.assertIn("HISTORICAL_PLAY_NOT_OPTIMAL_LABEL",r["review_flags"])
        self.assertFalse(r["training_eligible"])
        self.assertFalse(r["publish_eligible"])
    def test_no_fake_strategy(self):
        r=e.extract(fixture("[NEXT]\n\n[show NS]"))
        self.assertIn("NO_STRATEGY_TEXT_MATCH",r["review_flags"])
        self.assertIsNone(r["coach_difficulty"])
if __name__=="__main__":unittest.main()
