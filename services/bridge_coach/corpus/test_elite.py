import unittest
import import_elite as e
import importer as m

DEAL="N:AKQJT98765432... .AKQJT98765432.. ..AKQJT98765432. ...AKQJT98765432"
class EliteReplayTest(unittest.TestCase):
    def setUp(self):self.hands=m.canonical_deal(DEAL)[0]
    def test_trump_and_columns(self):
        tricks,part,won=e.replay(self.hands,"S","4H","W",["CA SA HA DA","CK SK HK DK","- - HQ DQ","*"])
        self.assertEqual([t["winner"] for t in tricks],["E","E"])
        self.assertEqual(tricks[1]["cards"][0],("E","HK"))
        self.assertEqual(part,[("E","HQ"),("S","DQ")])
        self.assertEqual(won,0)
    def test_notrump(self):
        tricks,part,won=e.replay(self.hands,"S","3NT","W",["CA SA HA DA","CK SK HK DK"])
        self.assertEqual([t["winner"] for t in tricks],["W","W"])
    def test_duplicate_play(self):
        with self.assertRaisesRegex(ValueError,"remaining hand"):
            e.replay(self.hands,"S","3NT","W",["CA SA HA DA","CA SK HK DK"])
    def test_revoke(self):
        h=m.canonical_deal("N:AKQJT9876543.2.. 2.AKQJT9876543.. ..AKQJT98765432. ...AKQJT98765432")[0]
        with self.assertRaisesRegex(ValueError,"revoke"):
            e.replay(h,"S","4H","W",["CA SA HA DA","CK SK HK DK"])
    def test_wrong_opening_seat(self):
        with self.assertRaisesRegex(ValueError,"opening leader"):
            e.replay(self.hands,"S","3NT","N",[])
    def test_invalid_partial(self):
        with self.assertRaisesRegex(ValueError,"partial trick"):
            e.replay(self.hands,"S","3NT","W",["CA - HA DA"])
    def test_rights_flags(self):
        self.assertFalse(e.RIGHTS["training"])
        self.assertFalse(e.RIGHTS["publish"])
    def test_non_game_rejected(self):
        r={"tags":{"Deal":DEAL,"Declarer":"S","Contract":"2NT","Result":"8","Play":"W"},"comments":[],"play":[],"auction":[]}
        with self.assertRaisesRegex(ValueError,"not game"):
            e.normalize(r,e.PREFIXES[1]+"/test.pbn","sha",1)
if __name__=="__main__":unittest.main()
