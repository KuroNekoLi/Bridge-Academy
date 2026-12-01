"""Incremental C04-B source reviews; no solver certification or training."""
import argparse, collections, csv, io, json, re, sys
from pathlib import Path
import importer as m
import bind_semantic_reviews as b

B01_HASH="31d19260829d4a7a0d8f8acd009cded3d6248f9b6b4736c33c79c31ac186aff9"
PART=re.compile(r"b02_part([0-9]{2})_notes\.private\.json")

def merge(rows,es,baseline,parts):
    # Rebind B01 to compare all evidence and semantics with immutable first-batch artifact.
    if len(baseline)!=20 or len({r["id"] for r in baseline})!=20:raise ValueError("invalid B01")
    result=list(baseline)
    ids={r["id"] for r in result};families={r["family"] for r in result}
    if len(families)!=20:raise ValueError("duplicate B01 family")
    for name,items in parts:
        if not PART.fullmatch(name) or not isinstance(items,list) or not 1<=len(items)<=80:raise ValueError("invalid batch")
        for n in items:
            if not isinstance(n,list) or len(n)!=13:raise ValueError("invalid note")
            key=n[0]
            if key in ids:raise ValueError("duplicate review id")
            rec=b.bind(n,rows[key],es[key])
            if rec["family"] in families:raise ValueError("duplicate review family")
            if not (rec["source_skill_path"] or "").startswith("declarer_play/"):raise ValueError("B02 requires dedicated lesson")
            rec["batch"]="B02"
            rec["batch_part"]=name.removesuffix("_notes.private.json")
            result.append(rec);ids.add(key);families.add(rec["family"])
    if len(result)>100:raise ValueError("B02 target exceeded")
    return result

def run(root):
    raw=(root/"organized_v1/corpus_5000_curated.jsonl").read_bytes()
    ev=(root/"knowledge_c04_v1/lesson_evidence_689.jsonl").read_bytes()
    if m.digest(raw)!=b.BASE or m.digest(ev)!=b.EVIDENCE:raise ValueError("baseline mismatch")
    rows={r["id"]:r for r in map(json.loads,raw.splitlines())}
    es={r["id"]:r for r in map(json.loads,ev.splitlines())}
    if len(rows)!=5000 or len(es)!=689:raise ValueError("baseline count")
    out=root/"knowledge_c04b_chatgpt"
    old=(out/"b01_semantic_reviews.private.jsonl").read_bytes()
    if m.digest(old)!=B01_HASH:raise ValueError("B01 immutable artifact changed")
    baseline=list(map(json.loads,old.splitlines()))
    original=json.loads((out/"b01_review_notes.private.json").read_bytes())
    if [b.bind(n,rows[n[0]],es[n[0]]) for n in original]!=baseline:raise ValueError("B01 rebind mismatch")
    files=sorted(out.glob("b02_part*_notes.private.json"))
    if not files:raise ValueError("no B02 notes")
    parts=[];part_hashes={}
    for f in files:
        raw_part=f.read_bytes();parts.append((f.name,json.loads(raw_part)));part_hashes[f.name]=m.digest(raw_part)
    result=merge(rows,es,baseline,parts)
    payload="".join(json.dumps(r,sort_keys=True,ensure_ascii=False)+"\n" for r in result).encode()
    m.atomic(out/"b02_cumulative_reviews.private.jsonl",payload)
    buf=io.StringIO(newline="");w=csv.writer(buf);w.writerow(["id","batch","source_skill","source_difficulty","objective_scope","review_status"])
    for r in result:w.writerow([r["id"],r["batch"],r["source_skill_path"],r["source_difficulty"],r["objective_scope"],r["review_status"]])
    m.atomic(out/"b02_cumulative_index.csv",buf.getvalue().encode("utf-8-sig"))
    new=result[20:]
    count=lambda vals:dict(sorted(collections.Counter(vals).items()))
    report={"phase":"C04-B","batch":"B02","target_cumulative":100,"scope":689,
        "source_reviewed":len(result),"b02_new":len(new),"b02_remaining":100-len(result),"b02_complete":len(result)==100,
        "q1_pending":457-len(result),"q2_pending":232,"pending_total":689-len(result),
        "claim_count":sum(len(r["claims"]) for r in result),
        "evidence_links":sum(len(c["evidence"]) for r in result for c in r["claims"].values()),
        "generation_hypotheses":len(result),"b02_by_source_skill":count(r["source_skill_path"] for r in new),
        "cumulative_by_source_skill":count(r["source_skill_path"] for r in result),
        "b02_source_difficulty":count(r["source_difficulty"] for r in new),
        "expert_certified":0,"solver_verified":0,"single_dummy_verified":0,"training_eligible":0,"publish_eligible":0,
        "input_sha256":b.BASE,"evidence_sha256":b.EVIDENCE,"b01_output_sha256":B01_HASH,
        "part_hashes":part_hashes,"output_sha256":m.digest(payload),
        "limits":"ChatGPT source interpretations and original design hypotheses; evidence references validated, semantic truth and strategy correctness not certified. Private research only. No local LLM or model training."}
    m.atomic(out/"b02_report.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
    print(json.dumps(report,ensure_ascii=False))
    return 0
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True,type=Path)
    sys.exit(run(p.parse_args().out))
