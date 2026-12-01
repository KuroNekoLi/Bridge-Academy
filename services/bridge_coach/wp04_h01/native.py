"""Bounded isolated suit bridge; results validated, no full-board proof."""
from dataclasses import asdict
import hashlib
import json
import subprocess
from pathlib import Path
from wp04_integration.native import COACH, PACKAGE_CONFIG, SOLVER

TOOL=COACH/"tool"/"generator_h01.dart"


def fingerprint():
    h=hashlib.sha256()
    paths=[TOOL,*sorted(Path(__file__).parent.glob("*.py")),
           *sorted((SOLVER/"lib").rglob("*.dart"))]
    for p in paths:
        h.update(str(p.relative_to(COACH)).encode()+b"\0"+p.read_bytes()+b"\0")
    return h.hexdigest()


def checked(model,r):
    if not isinstance(r,dict):
        raise ValueError
    if r.get("status")=="UNKNOWN":
        return {"status":"UNKNOWN","reason":r.get("reason") if r.get("reason") in {
            "WORLD_LIMIT","TIME_LIMIT","NODE_LIMIT","FRONTIER_LIMIT","MEMO_POLICY_LIMIT",
            "BATCH_TIMEOUT","MODEL_REJECTED"} else "MODEL_UNKNOWN"}
    if r.get("status")!="EXACT_WITHIN_MODEL":
        raise ValueError
    actions=r["actions"];total=r["total_weight"];best=r["best_weight"]
    holding=model.south if model.lead=="S" else model.north
    if (type(total) is not int or total<1 or type(best) is not int
        or not 0<=best<=total or set(actions)!=set(holding)
        or any(type(v) is not int or not 0<=v<=total for v in actions.values())
        or max(actions.values())!=best or type(r["world_count"]) is not int
        or not 1<=r["world_count"]<=64 or type(r["nodes"]) is not int or r["nodes"]<1
        or set(r["best_cards"])!=({k for k,v in actions.items() if v==best} if best else set())
        or r["guarantees_target_in_model"] is not (best==total)):
        raise ValueError
    return {k:r[k] for k in ("status","world_count","nodes","total_weight",
        "best_weight","best_cards","actions","guarantees_target_in_model")}


def batch(models,seconds,dart="dart"):
    if not 1<=len(models)<=256 or not 0<seconds<=300:
        raise ValueError("INVALID_MODEL_BUDGET")
    unknown=lambda reason:[{"status":"UNKNOWN","reason":reason} for _ in models]
    try:
        r=subprocess.run([dart,f"--packages={PACKAGE_CONFIG}",str(TOOL)],
            input=json.dumps({"version":1,"models":[asdict(m) for m in models],
                              "budget_ms":max(1,int(seconds*1000))})+"\n",
            capture_output=True,text=True,timeout=seconds+3)
        if r.returncode!=0:return unknown("NATIVE_FAILURE")
        result=json.loads(r.stdout)
        if result["version"]!=1 or len(result["results"])!=len(models):
            return unknown("INVALID_RESPONSE")
        return [checked(m,v) for m,v in zip(models,result["results"])]
    except (OSError,subprocess.TimeoutExpired):
        return unknown("NATIVE_TIMEOUT_OR_UNAVAILABLE")
    except (ValueError,KeyError,TypeError):
        return unknown("INVALID_RESPONSE")
