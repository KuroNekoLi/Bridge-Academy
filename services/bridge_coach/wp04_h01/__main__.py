"""Private H01 comparison and targeted generation, with actual DDS screening."""
import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
from generator.__main__ import fingerprint as core_fingerprint, private_write
from generator.core import CoreOracle
from generator.corpus_index import screen_corpus
from generator.solver_port import make_dds_request
from wp04_integration.__main__ import read_candidates
from wp04_integration.native import NativeWp03, implementation_fingerprint
from .generate import TECHNIQUES,generate_refined
from .models import hypotheses,evaluate_pair,VERSION
from .native import batch,fingerprint


def screen_pairs(pairs,native,seconds,dart):
    if not pairs:return []
    dds=native.batch("dds",[make_dds_request(c) for c,_ in pairs],seconds)
    suit=batch([m for _,p in pairs for m in (p.baseline,p.variant)],seconds,dart)
    records=[]
    for i,((c,comparison),d) in enumerate(zip(pairs,dds)):
        a,b=suit[2*i:2*i+2]
        outcome=evaluate_pair(a,b)
        feasible=(d["status"]=="DOUBLE_DUMMY_ONLY" and d["max_declarer_tricks"]>=c.level+6)
        # An improvement in isolated suit success mass is only model evidence.
        # No full-board strategy or alternative solution is certified.
        retained=feasible and outcome in ("VALUE_CHANGED","VALUE_AND_FIRST_ACTION_SET_CHANGED",
                                          "FIRST_ACTION_SET_CHANGED")
        records.append({"candidate":c.private_record(),"comparison":asdict(comparison),
                        "baseline":a,"variant":b,"dds":d,"model_difference":outcome,
                        "retained_research_candidate":retained,
                        "full_board_certified":False,"publish_eligible":False})
    return records


def aggregate(records):
    return {"comparisons":len(records),
            "dds_results":dict(Counter("FEASIBLE" if r["dds"]["status"]=="DOUBLE_DUMMY_ONLY" and
                r["dds"]["max_declarer_tricks"]>=r["candidate"]["level"]+6
                else "BELOW_TARGET" if r["dds"]["status"]=="DOUBLE_DUMMY_ONLY" else "UNKNOWN"
                for r in records)),
            "model_differences":dict(Counter(r["model_difference"] for r in records)),
            "model_statuses":dict(Counter(r[m]["status"] for r in records for m in ("baseline","variant"))),
            "retained_research_candidates":sum(r["retained_research_candidate"] for r in records),
            "baseline_model_guarantees":sum(r["baseline"].get("guarantees_target_in_model",False) for r in records),
            "variant_model_guarantees":sum(r["variant"].get("guarantees_target_in_model",False) for r in records),
            "full_board_certified":0,"publish_eligible":0}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",required=True)
    p.add_argument("--corpus",required=True)
    p.add_argument("--corpus-sha256",required=True)
    p.add_argument("--private-out",required=True)
    p.add_argument("--python",required=True)
    p.add_argument("--dart",default="dart")
    p.add_argument("--count",type=int,default=12)
    p.add_argument("--seed",type=int,default=314159)
    p.add_argument("--attempts",type=int,default=50000)
    p.add_argument("--generation-seconds",type=float,default=90)
    p.add_argument("--solver-seconds",type=float,default=90)
    args=p.parse_args(argv)
    try:
        core=CoreOracle(args.dart);rev=core_fingerprint(args.dart)
        native=NativeWp03(args.python,args.dart)
        if not 1<=args.solver_seconds<=290 or not 1<=args.count<=64:
            raise ValueError("INVALID_BUDGET")
        index,corpus=screen_corpus(args.corpus,args.corpus_sha256)
        baseline={}
        for t in (*TECHNIQUES,"COMBINING_CHANCES"):
            cs,sha=read_candidates(args.baseline,t,core,rev,15)
            for c in cs:index.add(c)
            if t in TECHNIQUES:baseline[t]=cs
        groups=[]
        for tech in TECHNIQUES:
            existing=baseline[tech]
            old=[(c,p) for c in existing for p in list(hypotheses(c))[:1]]
            old_records=screen_pairs(old,native,args.solver_seconds,args.dart)
            new,report=generate_refined(core,tech,args.seed,args.count,args.attempts,
                                        args.generation_seconds,rev,index)
            new_records=screen_pairs(new,native,args.solver_seconds,args.dart)
            groups.append({"technique":tech,
                "baseline_input_count":len(existing),"baseline":aggregate(old_records),
                "generation":report,"new":aggregate(new_records),
                "private_baseline":old_records,"private_new":new_records})
        summary={"scope":"ISOLATED_SUIT_MODEL_PLUS_FIXED_WORLD_DDS",
                 "model_version":VERSION,"h01_revision":fingerprint(),
                 "wp03_integration_revision":implementation_fingerprint(),
                 "core_revision":rev,"baseline_sha256":sha,"corpus_screen":corpus,
                 "groups":[{k:v for k,v in g.items() if not k.startswith("private_")} for g in groups],
                 "full_board_certified":0,"publish_eligible":0}
        private_write(args.private_out,{"schema_version":1,"summary":summary,"groups":groups})
        print(json.dumps(summary,sort_keys=True))
        return 0 if all(g["generation"]["accepted"]==args.count and
            g["new"]["model_statuses"].get("UNKNOWN",0)==0 and
            g["new"]["dds_results"].get("UNKNOWN",0)==0 and
            not g["new"]["model_differences"].get("INCONSISTENT_MONOTONICITY",0)
            for g in groups) else 3
    except Exception:
        print("H01_REQUEST_FAILED",file=sys.stderr)
        return 2


if __name__=="__main__":
    sys.exit(main())
