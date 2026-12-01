"""C04-B ChatGPT-assisted research note ingestion, not an automated solver."""
import argparse, collections, csv, io, json, sys
from pathlib import Path
import importer as m

BASE="1d70b0256ce1614333fa7f1e92468686f660cb0f0c24a33ca356dda95ea196d9"
EVIDENCE="59dc1a42307719279681c8e6d709cbea0dc008e2e9d9494651158f951ddb3d1e"
VERSION=1
CLAIM_FIELDS=("goal","strategy","conditions","mistake_and_consequence")
TYPES={"CONDITIONAL_SOURCE_CLAIM","PROBABILITY_SOURCE_CLAIM","SOURCE_INCONSISTENCY"}

def bind(note,row,ev):
    if not isinstance(note,list) or len(note)!=13:raise ValueError("invalid note shape")
    key,topics,goal,grefs,strategy,srefs,conditions,crefs,mistake,mrefs,design,kind,caveat=note
    if key!=row["id"] or key!=ev["id"] or row["family"]!=ev["family"]:raise ValueError("record mismatch")
    if row["rights_status"]!="LOCAL_RESEARCH_ONLY" or row["training_eligible"] is not False or row["publish_eligible"] is not False:raise ValueError("rights changed")
    if row["curation"]["review_queue"]!="Q1_ANNOTATED_COMPLETE":raise ValueError("B01 requires Q1")
    if not isinstance(topics,list) or not topics or any(not isinstance(t,str) or not t.isascii() or not t.replace("_","").isalnum() for t in topics) or len(set(topics))!=len(topics):raise ValueError("invalid technique candidates")
    if kind not in TYPES or any(not isinstance(t,str) or not t.strip() for t in (goal,strategy,conditions,mistake,design,caveat)):raise ValueError("incomplete review")
    source=row["commentary_private"]
    if m.digest(source.encode())!=ev["source_commentary_sha256"]:raise ValueError("source commentary mismatch")
    byid={s["segment_id"]:s for s in ev["segments"] if s["kind"]=="SOURCE_NARRATIVE"}
    def refs(ids):
        if not isinstance(ids,list) or not ids or len(set(ids))!=len(ids):raise ValueError("missing or duplicate evidence IDs")
        result=[]
        for i in ids:
            if type(i)!=int or i not in byid:raise ValueError("invalid narrative reference")
            s=byid[i]
            if m.digest(source[s["start"]:s["end"]].encode())!=s["evidence_sha256"]:raise ValueError("source span mismatch")
            result.append({"segment_id":i,"start":s["start"],"end":s["end"],"sha256":s["evidence_sha256"]})
        return result
    claims={k:{"text_zh_TW":text,"evidence":refs(ids),"status":"CHATGPT_INTERPRETATION_REQUIRES_VALIDATION"}
      for k,text,ids in zip(CLAIM_FIELDS,(goal,strategy,conditions,mistake),(grefs,srefs,crefs,mrefs))}
    return {"schema_version":1,"review_version":VERSION,"batch":"B01","id":key,
      "family":row["family"],"source_id":row["source_id"],"source_skill_path":row.get("source_skill_path"),
      "source_difficulty":row.get("source_difficulty"),"source_commentary_sha256":ev["source_commentary_sha256"],
      "public_context":{k:row["public_context"].get(k) for k in ("contract","declarer","opening_lead")},
      "technique_candidates":topics,"claims":claims,
      "generation_hypothesis":{"text_zh_TW":design,"status":"ORIGINAL_DESIGN_HYPOTHESIS_NOT_VALIDATED"},
      "objective_scope":kind,"review_caveat":caveat,
      "review_status":"CHATGPT_SOURCE_REVIEWED_NOT_ENGINE_VERIFIED","expert_certified":False,
      "counterexample_verified":False,"solver_verified":False,"single_dummy_verified":False,
      "coach_difficulty":None,"rights_status":"LOCAL_RESEARCH_ONLY","training_eligible":False,"publish_eligible":False}

def run(root):
    raw=(root/"organized_v1/corpus_5000_curated.jsonl").read_bytes()
    ev=(root/"knowledge_c04_v1/lesson_evidence_689.jsonl").read_bytes()
    if m.digest(raw)!=BASE or m.digest(ev)!=EVIDENCE:raise ValueError("pinned baseline changed")
    rows={r["id"]:r for r in map(json.loads,raw.splitlines())}
    es={r["id"]:r for r in map(json.loads,ev.splitlines())}
    if len(rows)!=5000 or len(es)!=689:raise ValueError("baseline count")
    out=root/"knowledge_c04b_chatgpt"
    notes=(out/"b01_review_notes.private.json").read_bytes()
    items=json.loads(notes)
    if len(items)!=20 or len({n[0] for n in items})!=20:raise ValueError("B01 expects 20 unique reviews")
    records=[bind(n,rows[n[0]],es[n[0]]) for n in items]
    if len({r["family"] for r in records})!=20:raise ValueError("duplicate family")
    payload="".join(json.dumps(r,sort_keys=True,ensure_ascii=False)+"\n" for r in records).encode()
    m.atomic(out/"b01_semantic_reviews.private.jsonl",payload)
    buf=io.StringIO(newline="");w=csv.writer(buf);w.writerow(["id","source_skill","source_difficulty","objective_scope","review_status","pending"])
    for r in records:
        w.writerow([r["id"],r["source_skill_path"],r["source_difficulty"],r["objective_scope"],r["review_status"],"DDS;SINGLE_DUMMY;EXPERT_CERTIFICATION;RIGHTS"])
    m.atomic(out/"b01_review_index.csv",buf.getvalue().encode("utf-8-sig"))
    report={"phase":"C04-B","batch":"B01","scope":689,"q1_scope":457,
      "source_reviewed":len(records),"q1_pending":457-len(records),"q2_pending":232,
      "pending":689-len(records),"claim_count":sum(len(r["claims"]) for r in records),
      "evidence_links":sum(len(c["evidence"]) for r in records for c in r["claims"].values()),
      "by_source_skill":dict(sorted(collections.Counter(r["source_skill_path"] for r in records).items())),
      "objective_scope":dict(sorted(collections.Counter(r["objective_scope"] for r in records).items())),
      "source_difficulty":dict(sorted(collections.Counter(r["source_difficulty"] for r in records).items())),
      "generation_hypotheses":len(records),"expert_certified":0,"solver_verified":0,"single_dummy_verified":0,
      "training_eligible":0,"publish_eligible":0,"input_sha256":BASE,"evidence_sha256":EVIDENCE,
      "private_notes_sha256":m.digest(notes),"private_output_sha256":m.digest(payload),
      "limits":"ChatGPT case-by-case interpretations of source commentary; evidence span integrity checked mechanically, not semantic entailment or strategy proof. One source inconsistency flagged for independent investigation. Three earlier local-model proposals excluded. No model training, rights promotion, verified solution or counterexample; private research only."}
    m.atomic(out/"b01_report.json",(json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    print(json.dumps(report,ensure_ascii=False))
    return 0
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--out",required=True,type=Path)
    sys.exit(run(a.parse_args().out))
