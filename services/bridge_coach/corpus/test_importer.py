import unittest
import importer as m
import import_realbridge as rb
DEAL="N:AKQJT98765432... .AKQJT98765432.. ..AKQJT98765432. ...AKQJT98765432"
class ImporterTest(unittest.TestCase):
    def test_rotation(self):
        hands,h=m.canonical_deal(DEAL)
        other="E:"+" ".join(hands[s] for s in "ESWN")
        self.assertEqual(h,m.canonical_deal(other)[1])
        self.assertEqual(h,m.canonical_deal("N:"+" ".join(hands[s] for s in "ESWN"))[1])
    def test_duplicate(self):
        with self.assertRaises(ValueError):m.canonical_deal(DEAL.replace(".AKQJT98765432..","AKQJT98765432..."))
    def test_bad_count(self):
        with self.assertRaises(ValueError):m.canonical_deal(DEAL.replace("AKQJT98765432","AKQJT9876543",1))
    def test_parse_comments(self):
        text='[Event "Test"]\n[Board "1"]\n[Deal "'+DEAL+'"]\n[Declarer "S"]\n[Contract "3NT"]\n[Category "Declarer Play"]\n{[show NS]\n[Board "999"]\nMake a plan. [choose-card SA]}\n[Event "Next"]\n[Board "2"]\n[Deal "'+DEAL+'"]\n'
        records=list(m.parse_pbn(text))
        self.assertEqual(len(records),2)
        self.assertEqual(records[0]["tags"]["Board"],"1")
        self.assertEqual(m.normalize(records[0],"Test","sha",1)["material_role"],"DECLARER_LESSON")
    def test_bidding_only_rejected(self):
        rec={"tags":{"Deal":DEAL,"Declarer":"S","Contract":"3NT"},"comments":["Bid 3NT. Opening lead."],"auction":[],"play":[]}
        with self.assertRaises(ValueError):m.normalize(rec,"Test","sha",1)
    def test_mixed_accepted_not_training(self):
        rec={"tags":{"Deal":DEAL,"Declarer":"S","Contract":"3NT"},"comments":["Make a plan."],"auction":[],"play":[]}
        row=m.normalize(rec,"Test","sha",1)
        self.assertEqual(row["material_role"],"MIXED_BIDDING_PLAY")
        self.assertFalse(row["training_eligible"])
        self.assertFalse(row["publish_eligible"])
    def test_defense_excluded(self):
        rec={"tags":{"Deal":DEAL,"Declarer":"S","Contract":"3NT","Category":"Defense"},"comments":["Make a plan. [choose-card SA]"],"auction":[],"play":[]}
        with self.assertRaisesRegex(ValueError,"defense-only"):m.normalize(rec,"Test","sha",1)
    def test_rights_gate(self):
        self.assertFalse(m.RIGHTS["training"])
        self.assertFalse(m.RIGHTS["public_redistribution"])
    def test_allowlist(self):
        from pathlib import Path
        with self.assertRaises(ValueError):m.fetch("../../bad",Path("/tmp"))
class RealBridgeTest(unittest.TestCase):
    def setUp(self):
        self.rec={"tags":{"Deal":DEAL,"Board":"1"},"comments":["Declarer should preserve entries."],"auction":[],"play":[]}
        self.name="Eddie Kantar Bridge 13 Deals.pbn"
    def test_unknown_contract_not_invented(self):
        row=rb.normalized(self.rec,self.name,"sha",1)
        self.assertIsNone(row["public_context"]["contract"])
        self.assertIsNone(row["public_context"]["declarer"])
        self.assertEqual(row["material_role"],"DECLARER_LESSON")
        self.assertFalse(row["training_eligible"])
        self.assertFalse(row["publish_eligible"])
    def test_pure_auction_rejected(self):
        self.rec["comments"]=["Open one club. Respond one spade."]
        with self.assertRaisesRegex(ValueError,"no play-related"):
            rb.normalized(self.rec,self.name,"sha",1)
    def test_competition_not_lesson(self):
        row=rb.normalized(self.rec,"2022 Lords Vs Commons.pbn","sha",1)
        self.assertEqual(row["material_role"],"ANNOTATED_COMPETITION_REFERENCE")
    def test_invalid_lead(self):
        self.rec["tags"].update({"Declarer":"S","Contract":"3NT","Play":"W"})
        self.rec["play"]=["SA"]
        with self.assertRaisesRegex(ValueError,"lead not held"):
            rb.normalized(self.rec,self.name,"sha",1)
if __name__=="__main__":unittest.main()
