"""Screen original, reproducible offline candidates using the WP03 native solver."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time
from generator.__main__ import fingerprint, generator_fingerprint, private_write
from generator.core import CoreOracle
from generator.pipeline import Candidate, seed_for
from generator.solver_port import make_dds_request, make_sd_request
from generator.templates import TEMPLATES, parse_pbn
from .native import NativeWp03, implementation_fingerprint


def read_candidates(path, technique, core, core_rev, budget):
    raw=Path(path).expanduser().read_bytes()
    data=json.loads(raw)
    if data.get("schema_version")!=1 or data.get("generator_revision")!=generator_fingerprint():
        raise ValueError("MANIFEST_REVISION_MISMATCH")
    rows=[r for r in data["candidates"] if r["technique"]==technique]
    if not 1<=len(rows)<=128:
        raise ValueError("CANDIDATE_COUNT_OUT_OF_SCOPE")
    candidates=[]
    for row in rows:
        c=Candidate(**{k:row[k] for k in Candidate.__dataclass_fields__})
        if (c.parent_id is not None or c.mutation is not None
            or c.id!=row["id"] or c.family!=row["family"] or c.near!=row["near"]
            or c.core_revision!=core_rev or c.core_seed!=seed_for(c.seed,c.attempt)
            or row.get("source")!="INDEPENDENT_SYNTHETIC_CANDIDATE"
            or row.get("publication_status")!="BLOCKED"
            or row.get("training_eligible") is not False
            or c.declarer!="S"
            or c.level!=TEMPLATES[technique].level or c.strain!=TEMPLATES[technique].strain
            or TEMPLATES[technique].match(parse_pbn(c.pbn))!=c.opening_lead):
            raise ValueError("NOT_REPRODUCIBLE_ORIGINAL_CANDIDATE")
        candidates.append(c)
    if len({c.id for c in candidates})!=len(candidates):
        raise ValueError("DUPLICATE_CANDIDATE")
    # Do not accept an arbitrary live or imported deal merely because it has
    # the correct schema. Reconstruct the entire candidate from Core's seed.
    if core.sample([c.core_seed for c in candidates],budget)!=[c.pbn for c in candidates]:
        raise ValueError("SYNTHETIC_PROVENANCE_MISMATCH")
    return candidates,hashlib.sha256(raw).hexdigest()


def screen(core, native, candidates, seconds, sd_count):
    deadline=time.monotonic()+seconds
    results=native.batch("dds",[make_dds_request(c) for c in candidates],
                         max(.001, deadline-time.monotonic()))
    records=[]
    for c,r in zip(candidates,results):
        if r["status"]!="DOUBLE_DUMMY_ONLY":
            decision="DDS_UNKNOWN"
        elif r["max_declarer_tricks"]<c.level+6:
            decision="REJECT_FIXED_WORLD_BELOW_TARGET"
        else:
            decision="DDS_FEASIBLE_SINGLE_DUMMY_UNKNOWN"
        records.append({"candidate_id":c.id,"technique":c.technique,
                        "target":c.level+6,"dds":r,"decision":decision,
                        "single_dummy":{"status":"UNKNOWN","reason":"NOT_RUN"},
                        "publish_eligible":False})
    # A deterministic, bounded integration sample. No claim of calibrated
    # probability, global world coverage, or representative sampling.
    selected=[i for i,r in enumerate(records)
              if r["decision"]=="DDS_FEASIBLE_SINGLE_DUMMY_UNKNOWN"][:sd_count]
    remaining=deadline-time.monotonic()
    if selected and remaining>0:
        proofs=native.batch("sd",[make_sd_request(candidates[i]) for i in selected],remaining)
        for i,proof in zip(selected,proofs):
            records[i]["single_dummy"]=proof
    return records


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-file",required=True)
    parser.add_argument("--private-out",required=True)
    parser.add_argument("--technique",choices=sorted(TEMPLATES),required=True)
    parser.add_argument("--python",required=True,help="WP03 isolated native DDS Python")
    parser.add_argument("--dart",default="dart")
    parser.add_argument("--budget-seconds",type=float,default=90)
    parser.add_argument("--sd-count",type=int,default=3)
    args=parser.parse_args(argv)
    try:
        if not 1<=args.budget_seconds<=290 or not 0<=args.sd_count<=128:
            raise ValueError("INVALID_BUDGET")
        core=CoreOracle(args.dart)
        rev=fingerprint(args.dart)
        candidates,manifest_sha=read_candidates(args.private_file,args.technique,core,rev,15)
        native=NativeWp03(args.python,args.dart)
        start=time.monotonic()
        records=screen(core,native,candidates,args.budget_seconds,args.sd_count)
        aggregate={
            "scope":"FIXED_WORLD_DDS_SCREEN_ONLY",
            "technique":args.technique,"candidates":len(records),
            "manifest_sha256":manifest_sha,"core_revision":rev,
            "integration_revision":implementation_fingerprint(),
            "decisions":dict(Counter(r["decision"] for r in records)),
            "dds_binary_hashes":sorted({r["dds"]["binary_sha256"] for r in records
                                        if r["dds"]["status"]=="DOUBLE_DUMMY_ONLY"}),
            "sd_evaluated":sum(r["single_dummy"].get("reason")!="NOT_RUN" for r in records),
            "sd_bounded_worlds":sum(r["single_dummy"].get("world_count",0) for r in records),
            "sd_statuses":dict(Counter(r["single_dummy"]["status"] for r in records)),
            "sd_complete_coverage":sum(r["single_dummy"].get("coverage_complete") is True for r in records),
            "strategy_certified":0,"publish_eligible":0,
            "elapsed_seconds":round(time.monotonic()-start,6),
        }
        private_write(args.private_out,{"schema_version":1,"summary":aggregate,
                                        "results":records})
        print(json.dumps(aggregate,sort_keys=True))
        return 0 if aggregate["decisions"].get("DDS_UNKNOWN",0)==0 else 3
    except Exception:
        print("WP04_SCREEN_REQUEST_FAILED",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
