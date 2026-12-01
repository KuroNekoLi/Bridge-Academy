"""Native WP03 integration tests. Real DDS requires explicit opt-in."""
import dataclasses
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from generator.core import CoreOracle
from generator.__main__ import fingerprint, generator_fingerprint, private_write
from generator.pipeline import Candidate, generate
from generator.solver_port import make_dds_request, make_sd_request
from wp04_integration.__main__ import read_candidates, screen
from wp04_integration.native import NativeWp03, PACKAGE_CONFIG

PYTHON = os.environ.get("COACH_WP04_DDS_PYTHON")
DART = shutil.which("dart")


@unittest.skipUnless(DART and PYTHON and PACKAGE_CONFIG.is_file(),
                     "Native WP03 explicitly configured via COACH_WP04_DDS_PYTHON")
class NativeIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = CoreOracle(DART)
        cls.native = NativeWp03(PYTHON,DART)
        cls.rev = fingerprint(DART)
        results, report = generate(cls.core,"ENTRY_MANAGEMENT",1,42,20000,60,cls.rev)
        if len(results) != 1:
            raise AssertionError("candidate generation failed")
        cls.c = results[0][0]

    def test_known_fixed_world_outcomes(self):
        ranks="AKQJT98765432"
        pbn=f"N:...{ranks} ..{ranks}. .{ranks}.. {ranks}..."
        c=dataclasses.replace(self.c,pbn=pbn,strain="NT",level=3,opening_lead="SA")
        h=dataclasses.replace(c,strain="H",level=4)
        result=self.native.batch("dds",[make_dds_request(c),make_dds_request(h)],25)
        self.assertEqual([r["status"] for r in result],["DOUBLE_DUMMY_ONLY"]*2)
        self.assertEqual([r["max_declarer_tricks"] for r in result],[0,13])

    def test_native_screen_no_certification(self):
        rows=screen(self.core,self.native,[self.c],30,1)
        self.assertEqual(len(rows),1)
        self.assertIn(rows[0]["decision"],{"REJECT_FIXED_WORLD_BELOW_TARGET",
                                           "DDS_FEASIBLE_SINGLE_DUMMY_UNKNOWN"})
        self.assertFalse(rows[0]["publish_eligible"])
        self.assertEqual(rows[0]["single_dummy"]["status"],"UNKNOWN")

    def test_bounded_public_worlds(self):
        request=make_sd_request(self.c)
        result=self.native.batch("sd",[request],10)[0]
        self.assertEqual(result["status"],"UNKNOWN")
        self.assertEqual(result["wp03_status"],"unknown")
        self.assertEqual(result["world_count"],8)
        self.assertFalse(result["coverage_complete"])
        self.assertEqual(result["nodes"],0)

    def test_missing_native_python_fails_closed(self):
        bad=NativeWp03("/nonexistent/wp04-python",DART)
        result=bad.batch("dds",[make_dds_request(self.c)],10)
        self.assertEqual(result[0]["status"],"UNKNOWN")
        self.assertNotIn("max_declarer_tricks",result[0])

    def test_manifest_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"private.json"
            manifest={"schema_version":1,"generator_revision":generator_fingerprint(),
                      "candidates":[self.c.private_record()]}
            private_write(path,manifest)
            candidates,_=read_candidates(path,self.c.technique,self.core,self.rev,10)
            self.assertEqual([c.id for c in candidates],[self.c.id])
            manifest["candidates"][0]["core_seed"]+=1
            bad=Path(tmp)/"tampered.json"
            private_write(bad,manifest)
            with self.assertRaises(ValueError):
                read_candidates(bad,self.c.technique,self.core,self.rev,10)


if __name__=="__main__":
    unittest.main()
