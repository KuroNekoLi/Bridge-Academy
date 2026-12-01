"""H01 model assumptions, privacy boundary, and real WP03-B integration."""
import dataclasses
import os
import shutil
import unittest
from generator.core import CoreOracle
from generator.__main__ import fingerprint
from generator.identity import Dedup
from generator.pipeline import Candidate,seed_for
from generator.templates import parse_pbn,SUITS,SEATS,RANKS
from wp04_h01.generate import generate_refined
from wp04_h01.models import SuitModel,evaluate_pair,hypotheses,top_run
from wp04_h01.native import batch,checked,PACKAGE_CONFIG

DART=shutil.which("dart")


class H01ModelTests(unittest.TestCase):
    def test_top_run_ignores_access(self):
        self.assertEqual(top_run("AKQ87"),3)
        self.assertEqual(top_run("KQJT"),0)

    def test_comparison_unknown_and_monotonicity(self):
        a={"status":"EXACT_WITHIN_MODEL","total_weight":100,"world_count":4,
           "best_weight":20,"best_cards":["2"]}
        b={**a,"best_weight":40,"best_cards":["3"]}
        self.assertEqual(evaluate_pair(a,b),"VALUE_AND_FIRST_ACTION_SET_CHANGED")
        self.assertEqual(evaluate_pair(a,{**b,"best_cards":["2"]}),"VALUE_CHANGED")
        self.assertEqual(evaluate_pair(a,{**a,"best_cards":["3"]}),"FIRST_ACTION_SET_CHANGED")
        self.assertEqual(evaluate_pair(a,a),"NO_MEASURED_DIFFERENCE")
        self.assertEqual(evaluate_pair(b,a),"INCONSISTENT_MONOTONICITY")
        self.assertEqual(evaluate_pair(a,{"status":"UNKNOWN"}),"UNKNOWN")
        self.assertEqual(evaluate_pair(a,{**a,"total_weight":101}),"UNKNOWN")

    def test_response_contract(self):
        m=SuitModel("AQ","32","KJ","S",2,0,0,0,13,13)
        r={"status":"EXACT_WITHIN_MODEL","total_weight":100,"best_weight":40,
           "world_count":4,"nodes":10,"best_cards":["2"],"actions":{"2":40,"3":20},
           "guarantees_target_in_model":False}
        self.assertEqual(checked(m,r),r)
        for patch in ({"best_weight":41},{"best_cards":["3"]},{"actions":{"2":40}},
                      {"guarantees_target_in_model":True},{"total_weight":0}):
            with self.assertRaises(ValueError):checked(m,{**r,**patch})


@unittest.skipUnless(DART and PACKAGE_CONFIG.is_file(),"WP03-B Dart package configured")
class H01NativeTests(unittest.TestCase):
    def test_wp03_b_known_isolated_goldens(self):
        a=SuitModel("AQ","32","KJ","S",2,0,0,0,13,13)
        b=dataclasses.replace(a,east_vacancies=1,west_vacancies=1)
        results=batch([a,b],15,DART)
        self.assertEqual([r["status"] for r in results],["EXACT_WITHIN_MODEL"]*2)
        self.assertEqual((results[0]["best_weight"],results[0]["total_weight"]),(5408312,10400600))
        self.assertTrue(results[1]["guarantees_target_in_model"])

    def test_native_unavailable_is_unknown(self):
        model=SuitModel("AQ","32","KJ","S",2,0,0,0,13,13)
        self.assertEqual(batch([model],1,"/nonexistent/dart")[0]["status"],"UNKNOWN")

    def test_refined_generation_and_hidden_hands_invariance(self):
        core=CoreOracle(DART);rev=fingerprint(DART)
        rows,report=generate_refined(core,"ENTRY_MANAGEMENT",314159,1,20000,60,rev,Dedup())
        self.assertEqual(report["accepted"],1)
        self.assertEqual(report["attempts_examined"],1+sum(report["rejections"].values()))
        c,p=rows[0]
        self.assertEqual(core.sample([seed_for(c.seed,c.attempt)],10),[c.pbn])
        self.assertEqual(p.variant.north_entries,p.baseline.north_entries+1)
        self.assertEqual(dataclasses.replace(p.variant,north_entries=0),p.baseline)
        h=parse_pbn(c.pbn)
        for x in SUITS:
            if h["E"][x] and any(x+r!=c.opening_lead for r in h["W"][x]):
                e=h["E"][x][0];w=next(r for r in h["W"][x] if x+r!=c.opening_lead)
                h["E"][x]=h["E"][x].replace(e,w);h["W"][x]=h["W"][x].replace(w,e)
                break
        else:self.fail("No hidden card swap")
        pbn="N:"+" ".join(".".join("".join(r for r in RANKS if r in h[s][x]) for x in SUITS) for s in SEATS)
        other=dataclasses.replace(c,pbn=pbn)
        self.assertNotEqual(c.id,other.id)
        self.assertEqual(list(hypotheses(c)),list(hypotheses(other)))
        self.assertNotIn("pbn",dataclasses.asdict(p.baseline))
        self.assertNotIn("seed",dataclasses.asdict(p.baseline))
        result=batch([p.baseline,p.variant],20,DART)
        self.assertNotEqual(evaluate_pair(*result),"INCONSISTENT_MONOTONICITY")


if __name__=="__main__":
    unittest.main()
