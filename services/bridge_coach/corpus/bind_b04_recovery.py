"""Attach independent ChatGPT historical observations to checked source play; do not promote B04 semantic claims."""
import argparse,collections,json
from pathlib import Path
import audit_b04_replay as a
import importer as m
KINDS={"HISTORICAL_DECISION_CANDIDATE","LIMITED_DECISION_EVIDENCE"}
def bind(note,play,audit,triage):
    a.require(note["id"]==play["id"]==audit["id"]==triage["id"],"id mismatch")
    a.require(audit["status"] in {"FULL_REPLAY_LEGAL_RESULT_MATCH","LEGAL_PREFIX_RESULT_COMPATIBLE"} and audit["source_file_hash_verified"] and audit["auction_verified"],"unaudited source")
    digest=a.digest(a.canonical({k:play[k] for k in ("public_context","hands_shdc","recorded_tricks","recorded_partial","recorded_result")}))
    a.require(digest==play["play_sha256"]==audit["play_sha256"] and play["source_file_sha256"]==audit["source_file_sha256"],"play digest mismatch")
    a.require(note["status"] in KINDS,"status")
    for field in ("observation_zh_TW","research_hypothesis_zh_TW","limit_zh_TW"):a.require(isinstance(note[field],str) and note[field].strip(),"missing interpretation")
    tricks=play["recorded_tricks"];partial=play["recorded_partial"]
    anchors=note["anchors"];a.require(isinstance(anchors,list) and len(anchors)>=2 and len({tuple(x) for x in anchors})==len(anchors),"anchors")
    dec=play["public_context"]["declarer"];has_action=False;refs=[]
    for i,seat,card in anchors:
        a.require(type(i)==int and 1<=i<=len(tricks)+bool(partial),"anchor trick")
        cards=tricks[i-1]["cards"] if i<=len(tricks) else partial
        a.require([seat,card] in cards,"anchor card not recorded")
        has_action|=a.SEATS.index(seat)%2==a.SEATS.index(dec)%2
        refs.append({"trick":i,"seat":seat,"card":card,"partial":i>len(tricks),"trick_sha256":a.digest(a.canonical(cards))})
    a.require(note["status"]!="HISTORICAL_DECISION_CANDIDATE" or has_action,"candidate without declarer action")
    return {**note,"anchors":refs,"play_sha256":digest,"source_file_sha256":play["source_file_sha256"],"previous_triage_sha256":a.digest(a.canonical(triage)),"previous_triage_preserved":True,"historical_play_is_optimal":None,"independent_strategy_proof":False,"solver_verified":False,"single_dummy_verified":False,"expert_certified":False,"training_eligible":False,"publish_eligible":False,"review_status":"REPLAY_INTERPRETATION_NOT_OPTIMALITY_PROOF"}
def run(root):
    o=root/"knowledge_c04b_chatgpt"
    base=(o/"b04_cumulative_reviews.private.jsonl").read_bytes();a.require(a.digest(base)==a.CHECKPOINT,"baseline changed")
    summary=json.loads((o/"b04_replay_audit_summary.json").read_bytes())
    inputs=[(o/"b04_replay_audit.private.jsonl").read_bytes(),(o/"b04_recovered_plays.private.jsonl").read_bytes()]
    a.require(a.digest(inputs[0])==summary["audit_sha256"] and a.digest(inputs[1])==summary["recovered_play_sha256"],"audit changed")
    audits,plays=[{r["id"]:r for r in map(json.loads,b.splitlines())} for b in inputs]
    tri={n["id"]:n for f in sorted(o.glob("b04_triage*.private.json")) for n in json.loads(f.read_bytes())}
    notes=json.loads((o/"b04_recovery_notes.private.json").read_bytes())
    a.require(len(notes)==len(audits)==len(plays)==len(tri)==36 and {n["id"] for n in notes}==set(audits)==set(plays)==set(tri),"coverage")
    results=[bind(n,plays[n["id"]],audits[n["id"]],tri[n["id"]]) for n in notes]
    q1={r["id"] for r in map(json.loads,(root/"organized_v1/corpus_5000_curated.jsonl").read_bytes().splitlines()) if r["curation"]["review_queue"]=="Q1_ANNOTATED_COMPLETE"}
    ids={r["id"] for r in map(json.loads,base.splitlines())}
    a.require(len(ids)==421 and not ids&set(tri) and ids|set(tri)==q1 and len(q1)==457,"disposition")
    payload=b"".join(a.canonical(r)+b"\n" for r in results)
    report={**summary,"replay_research_records":len(results),"replay_research_statuses":dict(collections.Counter(r["status"] for r in results)),"replay_anchor_count":sum(len(r["anchors"]) for r in results),"q1_disposition":len(q1),"semantic_source_reviews":421,"semantic_target_remaining":36,"q2_pending":232,"recovery_notes_sha256":a.digest((o/"b04_recovery_notes.private.json").read_bytes()),"recovery_reviews_sha256":a.digest(payload),"semantic_target_met":False,"evidence_recovery_complete":True,"expert_certified":0,"solver_verified":0,"single_dummy_verified":0,"training_eligible":0,"publish_eligible":0}
    m.atomic(o/"b04_recovery_reviews.private.jsonl",payload);m.atomic(o/"b04_recovery_summary.json",a.canonical(report)+b"\n")
    print(json.dumps(report))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);run(p.parse_args().out)
