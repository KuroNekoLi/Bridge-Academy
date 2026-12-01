"""C04-B B03 incremental case-by-case source reviews. Not a solver."""
import argparse,collections,csv,io,json,re,sys
from pathlib import Path
import importer as m
import bind_semantic_reviews as b
import merge_semantic_reviews as b2

B02_HASH="9322223a378f0af28c7ea981f05c56b74ed7617d53c1f06a97030800f01f3f40"
PART=re.compile(r"b03_part([0-9]{2})_notes\.private\.json")
def merge(rows,es,baseline,parts):
    if len(baseline)!=100:raise ValueError("B02 count")
    result=list(baseline);ids={r["id"] for r in result};families={r["family"] for r in result}
    if len(ids)!=100 or len(families)!=100:raise ValueError("duplicate B02")
    for name,items in parts:
        if not PART.fullmatch(name) or not isinstance(items,list) or not 1<=len(items)<=100:raise ValueError("invalid part")
        for n in items:
            if not isinstance(n,list) or len(n)!=13:raise ValueError("invalid note")
            key=n[0]
            if key in ids:raise ValueError("duplicate review id")
            r=rows[key];rec=b.bind(n,r,es[key])
            if rec["family"] in families:raise ValueError("duplicate review family")
            role=r["material_role"]
            if role not in ("DECLARER_LESSON","GENERAL_PRACTICE_WITH_PLAY"):raise ValueError("B03 role out of scope")
            rec["batch"]="B03";rec["batch_part"]=name.removesuffix("_notes.private.json")
            result.append(rec);ids.add(key);families.add(rec["family"])
    if len(result)>200:raise ValueError("B03 target exceeded")
    return result

def run(root):
    raw=(root/"organized_v1/corpus_5000_curated.jsonl").read_bytes()
    ev=(root/"knowledge_c04_v1/lesson_evidence_689.jsonl").read_bytes()
    if m.digest(raw)!=b.BASE or m.digest(ev)!=b.EVIDENCE:raise ValueError("baseline mismatch")
    rows={r["id"]:r for r in map(json.loads,raw.splitlines())}
    es={r["id"]:r for r in map(json.loads,ev.splitlines())}
    if len(rows)!=5000 or len(es)!=689:raise ValueError("baseline count")
    out=root/"knowledge_c04b_chatgpt"
    old=(out/"b02_cumulative_reviews.private.jsonl").read_bytes()
    if m.digest(old)!=B02_HASH:raise ValueError("B02 artifact changed")
    old1=(out/"b01_semantic_reviews.private.jsonl").read_bytes()
    if m.digest(old1)!=b2.B01_HASH:raise ValueError("B01 artifact changed")
    baseline=list(map(json.loads,old.splitlines()))
    orig=json.loads((out/"b01_review_notes.private.json").read_bytes())
    original=list(map(json.loads,old1.splitlines()))
    if [b.bind(n,rows[n[0]],es[n[0]]) for n in orig]!=original:raise ValueError("B01 rebind mismatch")
    parts2=[(f.name,json.loads(f.read_bytes())) for f in sorted(out.glob("b02_part*_notes.private.json"))]
    if b2.merge(rows,es,original,parts2)!=baseline:raise ValueError("B02 rebind mismatch")
    files=sorted(out.glob("b03_part*_notes.private.json"))
    if not files:raise ValueError("no B03 notes")
    parts=[];hashes={}
    for f in files:
        raw_part=f.read_bytes();parts.append((f.name,json.loads(raw_part)));hashes[f.name]=m.digest(raw_part)
    result=merge(rows,es,baseline,parts)
    payload="".join(json.dumps(r,sort_keys=True,ensure_ascii=False)+"\n" for r in result).encode()
    m.atomic(out/"b03_cumulative_reviews.private.jsonl",payload)
    buf=io.StringIO(newline="");w=csv.writer(buf);w.writerow(["id","batch","source_skill","source_difficulty","role","objective_scope","review_status"])
    for r in result:w.writerow([r["id"],r["batch"],r["source_skill_path"],r["source_difficulty"],rows[r["id"]]["material_role"],r["objective_scope"],r["review_status"]])
    m.atomic(out/"b03_cumulative_index.csv",buf.getvalue().encode("utf-8-sig"))
    new=result[100:]
    count=lambda vals:dict(sorted(collections.Counter(vals).items()))
    report={"phase":"C04-B","batch":"B03","target_cumulative":200,"scope":689,
      "source_reviewed":len(result),"b03_new":len(new),"b03_remaining":200-len(result),"b03_complete":len(result)==200,
      "q1_pending":457-len(result),"q2_pending":232,"pending_total":689-len(result),
      "claim_count":sum(len(r["claims"]) for r in result),"evidence_links":sum(len(c["evidence"]) for r in result for c in r["claims"].values()),
      "generation_hypotheses":len(result),"b03_by_role":count(rows[r["id"]]["material_role"] for r in new),
      "cumulative_by_source_skill":count(r["source_skill_path"] for r in result),
      "cumulative_source_difficulty":count(r["source_difficulty"] for r in result),
      "expert_certified":0,"solver_verified":0,"single_dummy_verified":0,"training_eligible":0,"publish_eligible":0,
      "input_sha256":b.BASE,"evidence_sha256":b.EVIDENCE,"b02_output_sha256":B02_HASH,"part_hashes":hashes,"output_sha256":m.digest(payload),
      "limits":"Case-by-case ChatGPT source interpretations. Evidence reference integrity only; not semantic truth, best-play proof, independent counterexample, difficulty or rights certification. Private research only."}
    m.atomic(out/"b03_report.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
    print(json.dumps(report,ensure_ascii=False));return 0
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True,type=Path)
    sys.exit(run(p.parse_args().out))
