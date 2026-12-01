"""C04-B B04 incremental research, with explicit historical-play separation."""
import argparse,collections,csv,io,json,re,sys
from pathlib import Path
import importer as m
import bind_semantic_reviews as b
import merge_semantic_reviews as b2
import merge_b03_reviews as b3
B03_HASH="a7b398d184df83affcb6e12c683ba87739509b1bbb27ebe94c4207abe64c81b1"
PART=re.compile(r"b04_part([0-9]{2})_notes\.private\.json")
TEACHING={"DECLARER_LESSON","GENERAL_PRACTICE_WITH_PLAY"}
HISTORICAL={"ANNOTATED_ELITE_COMPETITION","ANNOTATED_COMPETITION_REFERENCE"}
def merge(rows,es,baseline,parts):
    if len(baseline)!=200:raise ValueError("B03 count")
    result=list(baseline);ids={r["id"] for r in result};families={r["family"] for r in result}
    if len(ids)!=200 or len(families)!=200:raise ValueError("duplicate B03")
    for name,items in parts:
        if not PART.fullmatch(name) or not isinstance(items,list) or not 1<=len(items)<=257:raise ValueError("invalid part")
        for n in items:
            if not isinstance(n,list) or len(n)!=13:raise ValueError("invalid note")
            key=n[0]
            if key in ids:raise ValueError("duplicate review id")
            r=rows[key];rec=b.bind(n,r,es[key])
            if rec["family"] in families:raise ValueError("duplicate review family")
            role=r["material_role"]
            if role not in TEACHING|HISTORICAL:raise ValueError("B04 role out of scope")
            rec["batch"]="B04";rec["batch_part"]=name.removesuffix("_notes.private.json")
            rec["material_role"]=role
            rec["source_review_kind"]="HISTORICAL_OR_COMPETITION_COMMENTARY" if role in HISTORICAL else "PEDAGOGICAL_SOURCE_INTERPRETATION"
            rec["historical_play_is_optimal"]=None
            rec["independent_strategy_proof"]=False
            if role in HISTORICAL:
                rec["review_status"]="COMPETITION_COMMENTARY_REVIEWED_NOT_ENGINE_VERIFIED"
                for claim in rec["claims"].values():
                    claim["status"]="HISTORICAL_COMMENTARY_INTERPRETATION_REQUIRES_VALIDATION"
            result.append(rec);ids.add(key);families.add(rec["family"])
    if len(result)>457:raise ValueError("B04 target exceeded")
    return result

def validate_triage(rows,es,done,items):
    seen=set()
    for n in items:
        key=n["id"]
        if key in done or key in seen:raise ValueError("triage duplicate or already reviewed")
        r=rows[key]
        if r["material_role"] not in HISTORICAL or r["curation"]["review_queue"]!="Q1_ANNOTATED_COMPLETE":raise ValueError("triage scope")
        if n["status"]!="NEEDS_PLAY_EVIDENCE_NOT_REVIEWED" or not n["reason"].strip():raise ValueError("triage status")
        source=r["commentary_private"];ev=es[key]
        if m.digest(source.encode())!=ev["source_commentary_sha256"]:raise ValueError("triage source mismatch")
        byid={s["segment_id"]:s for s in ev["segments"] if s["kind"]=="SOURCE_NARRATIVE"}
        refs=n["segment_ids"]
        if not refs or len(set(refs))!=len(refs):raise ValueError("triage evidence missing or duplicate")
        for i in refs:
            if type(i)!=int or i not in byid:raise ValueError("triage evidence reference")
            s=byid[i]
            if m.digest(source[s["start"]:s["end"]].encode())!=s["evidence_sha256"]:raise ValueError("triage evidence mismatch")
        seen.add(key)
    return len(seen)

def run(root):
    raw=(root/"organized_v1/corpus_5000_curated.jsonl").read_bytes()
    ev=(root/"knowledge_c04_v1/lesson_evidence_689.jsonl").read_bytes()
    if m.digest(raw)!=b.BASE or m.digest(ev)!=b.EVIDENCE:raise ValueError("baseline mismatch")
    rows={r["id"]:r for r in map(json.loads,raw.splitlines())};es={r["id"]:r for r in map(json.loads,ev.splitlines())}
    if len(rows)!=5000 or len(es)!=689:raise ValueError("baseline count")
    out=root/"knowledge_c04b_chatgpt"
    old=[]
    for filename,hsh in (("b01_semantic_reviews.private.jsonl",b2.B01_HASH),("b02_cumulative_reviews.private.jsonl",b3.B02_HASH),("b03_cumulative_reviews.private.jsonl",B03_HASH)):
        data=(out/filename).read_bytes()
        if m.digest(data)!=hsh:raise ValueError("immutable artifact changed: "+filename)
        old.append(list(map(json.loads,data.splitlines())))
    orig=json.loads((out/"b01_review_notes.private.json").read_bytes())
    if [b.bind(n,rows[n[0]],es[n[0]]) for n in orig]!=old[0]:raise ValueError("B01 rebind mismatch")
    def parts_of(stage):
        files=sorted(out.glob(stage+"_part*_notes.private.json"))
        if not files:raise ValueError("no "+stage+" notes")
        parts=[];hashes={}
        for f in files:
            data=f.read_bytes();parts.append((f.name,json.loads(data)));hashes[f.name]=m.digest(data)
        return parts,hashes
    if b2.merge(rows,es,old[0],parts_of("b02")[0])!=old[1]:raise ValueError("B02 rebind mismatch")
    if b3.merge(rows,es,old[1],parts_of("b03")[0])!=old[2]:raise ValueError("B03 rebind mismatch")
    parts,hashes=parts_of("b04")
    result=merge(rows,es,old[2],parts)
    done={r["id"] for r in result}
    pending=[r for r in rows.values() if r["id"] not in done and r["curation"]["review_queue"]=="Q1_ANNOTATED_COMPLETE"]
    if len(pending)!=457-len(result):raise ValueError("Q1 accounting mismatch")
    triage=[];triage_hashes={}
    for f in sorted(out.glob("b04_triage*.private.json")):
        data=f.read_bytes();items=json.loads(data)
        if not isinstance(items,list):raise ValueError("triage shape")
        triage.extend(items);triage_hashes[f.name]=m.digest(data)
    triage_count=validate_triage(rows,es,done,triage)
    payload="".join(json.dumps(r,sort_keys=True,ensure_ascii=False)+"\n" for r in result).encode()
    m.atomic(out/"b04_cumulative_reviews.private.jsonl",payload)
    buf=io.StringIO(newline="");w=csv.writer(buf);w.writerow(["id","batch","source_skill","source_difficulty","role","objective_scope","review_status"])
    for r in result:w.writerow([r["id"],r["batch"],r["source_skill_path"],r["source_difficulty"],rows[r["id"]]["material_role"],r["objective_scope"],r["review_status"]])
    m.atomic(out/"b04_cumulative_index.csv",buf.getvalue().encode("utf-8-sig"))
    new=result[200:]
    count=lambda vals:dict(sorted(collections.Counter(vals).items()))
    report={"phase":"C04-B","batch":"B04","target_cumulative":457,"scope":689,
      "source_reviewed":len(result),"b04_new":len(new),"b04_remaining":len(pending),"b04_complete":len(result)==457,
      "q1_pending":len(pending),"q2_pending":232,"pending_total":689-len(result),
      "claim_count":sum(len(r["claims"]) for r in result),"evidence_links":sum(len(c["evidence"]) for r in result for c in r["claims"].values()),
      "generation_hypotheses":len(result),"b04_by_role":count(rows[r["id"]]["material_role"] for r in new),
      "q1_pending_by_role":count(r["material_role"] for r in pending),
      "objective_scope":count(r["objective_scope"] for r in result),
      "needs_play_evidence_not_reviewed":triage_count,"triage_hashes":triage_hashes,
      "expert_certified":0,"solver_verified":0,"single_dummy_verified":0,"training_eligible":0,"publish_eligible":0,
      "input_sha256":b.BASE,"evidence_sha256":b.EVIDENCE,"b03_output_sha256":B03_HASH,"part_hashes":hashes,"output_sha256":m.digest(payload),
      "limits":"Individual source interpretations only. Historical play is not proof of optimality. Evidence integrity does not establish strategy correctness, difficulty, independent counterexamples, or rights. Private research."}
    m.atomic(out/"b04_report.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
    print(json.dumps(report,ensure_ascii=False));return 0
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True,type=Path)
    sys.exit(run(p.parse_args().out))
