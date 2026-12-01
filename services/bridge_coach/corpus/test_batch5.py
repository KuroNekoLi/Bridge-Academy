import unittest
import import_batch5 as b
class Batch5Test(unittest.TestCase):
    def test_event_filter(self):
        self.assertTrue(b.eligible_event("2000-Orbis_Bermuda_Bowl/a.pbn"))
        self.assertFalse(b.eligible_event("comparisons/a.pbn"))
        self.assertFalse(b.eligible_event("singles/a.pbn"))
        self.assertFalse(b.eligible_event("1980-Autumn_Leaves_Regional/a.pbn"))
    def test_full_replay_priority(self):
        def r(n,anno=False,slam=False):
            return {"recorded_tricks":[None]*n,"expert_commentary_candidate":anno,"declared_target":12 if slam else 9}
        self.assertGreater(b.quality(r(13)),b.quality(r(12,slam=True)))
        self.assertGreater(b.quality(r(5,anno=True)),b.quality(r(13)))
if __name__=="__main__": unittest.main()
