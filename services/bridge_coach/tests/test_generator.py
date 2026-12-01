import dataclasses
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from generator.core import CoreOracle, CoreRejected, CoreUnavailable
from generator.identity import canonical, Dedup
from generator.pipeline import Candidate, generate, validate, contrastive, seed_for, verify_witness
from generator.solver_port import SolverReport, advisory, make_sd_request
from generator.templates import parse_pbn, TEMPLATES, SEATS, SUITS
from generator.__main__ import private_write, fingerprint
from generator.corpus_index import screen_corpus

DART = shutil.which("dart")


@unittest.skipUnless(DART, "Dart Bridge Core unavailable")
class GeneratorCoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CoreOracle(DART)
        cls.rev = fingerprint(DART)
        cls.results = {}
        index = Dedup()
        for technique in TEMPLATES:
            candidates, report = generate(cls.core, technique, 3, 42, 20000, 90, cls.rev,index)
            if len(candidates) != 3:
                raise AssertionError("expected structural candidates; "+str(report))
            cls.results[technique] = (candidates,report)
        cls.c = cls.results["ENTRY_MANAGEMENT"][0][0][0]

    def test_seed_reproducible(self):
        a = self.core.sample([seed_for(42,0),seed_for(42,1)],10)
        self.assertEqual(a,self.core.sample([seed_for(42,0),seed_for(42,1)],10))
        self.assertNotEqual(a[0],a[1])

    def test_each_template_three_core_valid_candidates(self):
        ids, families, near = set(),set(),set()
        for technique,(items,report) in self.results.items():
            self.assertEqual(report["stop"],"TARGET_REACHED")
            self.assertEqual(report["attempts_examined"],3+sum(report["rejections"].values()))
            for c,v in items:
                self.assertEqual(TEMPLATES[technique].match(parse_pbn(c.pbn)),c.opening_lead)
                self.assertEqual(c.core_revision,self.rev)
                self.assertEqual(v.evidence[0].status,"PASS")
                self.assertEqual(v.status,"UNVERIFIED_CANDIDATE")
                self.assertFalse(v.publish_eligible)
                self.assertNotIn(c.id,ids)
                self.assertNotIn(c.family,families)
                self.assertNotIn(c.near,near)
                ids.add(c.id);families.add(c.family);near.add(c.near)

    def test_replay_rejects_duplicate_card(self):
        with self.assertRaises(CoreRejected):
            self.core.replay(self.c,[self.c.opening_lead,self.c.opening_lead],10)

    def test_wrong_lead(self):
        h=parse_pbn(self.c.pbn)
        wrong=next(x+h["S"][x][0] for x in SUITS if h["S"][x])
        v=validate(dataclasses.replace(self.c,opening_lead=wrong),self.core,10)
        self.assertEqual(v.status,"REJECTED")

    def test_bad_deal(self):
        c=dataclasses.replace(self.c,pbn="N:A... A... A... A...")
        with self.assertRaises(CoreRejected):
            self.core.replay(c,["SA"],10)

    def test_dedup_and_rotation(self):
        c=self.c
        h=parse_pbn(c.pbn)
        rotated="N:"+" ".join(".".join(h[s][x] for x in SUITS) for s in "WNES")
        self.assertEqual(c.family,canonical(rotated,"W"))
        self.assertNotEqual(c.id,dataclasses.replace(c,level=4).id)
        d=Dedup();self.assertIsNone(d.reason(c));d.add(c)
        self.assertEqual(d.reason(c),"DUPLICATE_FAMILY")
        d=Dedup(near=[c.near]);self.assertEqual(d.reason(c),"POTENTIAL_NEAR_DUPLICATE")

    def test_suit_permutation(self):
        c=self.c;h=parse_pbn(c.pbn)
        swapped="N:"+" ".join(".".join(h[s][x] for x in "HSDC") for s in SEATS)
        lead={"S":"H","H":"S","D":"D","C":"C"}[c.opening_lead[0]]+c.opening_lead[1:]
        self.assertEqual(c.id,dataclasses.replace(c,pbn=swapped,opening_lead=lead).id)
        self.assertEqual(c.family,canonical(swapped,"S"))

    def test_contrastive_low_card_swap(self):
        c=self.c;h=parse_pbn(c.pbn)
        for suit in SUITS:
            a=[r for r in h["N"][suit] if r in "98765432"]
            b=[r for r in h["S"][suit] if r in "98765432"]
            if a and b:
                child,v=contrastive(c,"N","S",suit,a[0],b[0],self.core,10)
                break
        else:
            self.fail("No suitable low-card swap")
        self.assertEqual(child.parent_id,c.id)
        self.assertEqual(child.opening_lead,c.opening_lead)
        self.assertNotEqual(child.id,c.id)
        self.assertEqual(child.near,c.near)
        self.assertEqual(v.evidence[0].status,"PASS")
        self.assertFalse(v.publish_eligible)

    def test_invalid_swap(self):
        with self.assertRaises(ValueError):
            contrastive(self.c,"N","N","S","A","K",self.core,10)

    def test_no_private_repr(self):
        self.assertNotIn(self.c.pbn,repr(self.c))

    def test_timeout_and_unavailable_fail_closed(self):
        v=validate(self.c,self.core,0)
        self.assertEqual(v.evidence[0].status,"UNKNOWN")
        self.assertFalse(v.publish_eligible)
        v=validate(self.c,CoreOracle("/nonexistent-dart"),1)
        self.assertEqual(v.evidence[0].status,"UNKNOWN")

    def test_solver_mock_cannot_promote(self):
        c=self.c
        class Mock:
            def evaluate_dds(self, request, timeout):
                return SolverReport(request.candidate_id,"mock", "PROVEN_WITHIN_SCOPE",2,True,"fake")
            def evaluate_single_dummy(self, request, timeout):
                return SolverReport(request.observation_id,"mock", "PROVEN_WITHIN_SCOPE",2,True,"fake")
        self.assertEqual(set(advisory(c,Mock(),1).values()),{"SOLVER_REPORT_UNVERIFIED"})
        self.assertEqual(set(advisory(c,None,1).values()),{"WP03_ADAPTER_NOT_CONFIGURED"})
        v=validate(c,self.core,10,Mock())
        self.assertFalse(v.publish_eligible)
        self.assertTrue(all(e.status=="UNKNOWN" for e in v.evidence if e.stage in ("DDS","SINGLE_DUMMY")))

    def test_single_dummy_observation_excludes_hidden_world(self):
        c=self.c;h=parse_pbn(c.pbn)
        obs=make_sd_request(c)
        self.assertEqual({s for s,_ in obs.known_hands},{"S","N"})
        self.assertNotIn("full_world_pbn",dataclasses.asdict(obs))
        self.assertNotIn("seed",dataclasses.asdict(obs))
        self.assertNotIn("candidate_id",dataclasses.asdict(obs))
        # Swap one unplayed defender card without changing visible hands.
        for x in SUITS:
            if h["E"][x] and any(x+r!=c.opening_lead for r in h["W"][x]):
                e=h["E"][x][0];w=next(r for r in h["W"][x] if x+r!=c.opening_lead)
                h["E"][x]=h["E"][x].replace(e,w);h["W"][x]=h["W"][x].replace(w,e)
                break
        else:
            self.fail("No hidden-card mutation")
        from generator.templates import RANKS
        pbn="N:"+" ".join(".".join("".join(r for r in RANKS if r in h[s][x]) for x in SUITS) for s in SEATS)
        c2=dataclasses.replace(c,pbn=pbn)
        self.assertNotEqual(c.id,c2.id)
        self.assertEqual(obs,make_sd_request(c2))

    def test_full_witness_replay_and_outcome(self):
        ranks="AKQJT98765432"
        pbn=f"N:...{ranks} ..{ranks}. .{ranks}.. {ranks}..."
        c=dataclasses.replace(self.c,pbn=pbn,strain="NT",level=3,opening_lead="SA")
        trace=[s+r for r in ranks for s in "SCDH"]
        self.assertEqual(verify_witness(c,trace,"DOWN",self.core,10).status,"PASS")
        self.assertEqual(verify_witness(c,trace,"MADE",self.core,10).status,"REJECTED")
        self.assertEqual(verify_witness(c,trace[:-1],"DOWN",self.core,10).status,"REJECTED")
        trace[-1]=trace[-2]
        self.assertEqual(verify_witness(c,trace,"DOWN",self.core,10).status,"REJECTED")

    def test_private_corpus_screen(self):
        c=self.c;h=parse_pbn(c.pbn)
        row={"id":"private-test","hands_shdc":{s:".".join(h[s][x] for x in SUITS) for s in SEATS}}
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/"source.jsonl";raw=(json.dumps(row)+"\n").encode();file.write_bytes(raw)
            idx,report=screen_corpus(file,hashlib.sha256(raw).hexdigest(),1)
            self.assertEqual(report["records"],1)
            self.assertEqual(idx.reason(c),"DUPLICATE_FAMILY")
            with self.assertRaises(ValueError):screen_corpus(file,"bad",1)
            with self.assertRaises(ValueError):screen_corpus(file,hashlib.sha256(raw).hexdigest(),2)

    def test_private_output_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"private.json"
            private_write(p,{"candidates":[self.c.private_record()]})
            self.assertEqual(p.stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):private_write(p,{})
            self.assertEqual(json.loads(p.read_text())["candidates"][0]["id"],self.c.id)

    def test_bad_request_budget(self):
        with self.assertRaises(ValueError):
            generate(self.core,"ENTRY_MANAGEMENT",0,42,100,1,self.rev)

    def test_bounded_attempts(self):
        items,report=generate(self.core,"ENTRY_MANAGEMENT",3,42,1,10,self.rev)
        self.assertLessEqual(report["attempts_examined"],1)
        self.assertEqual(report["stop"],"ATTEMPT_BUDGET")
        self.assertEqual(report["publish_eligible"],0)


if __name__=="__main__":
    unittest.main()
