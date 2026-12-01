"""B05 Q2 original-source audit and context-separated semantic notes."""
import argparse,collections,json,re
from pathlib import Path
from urllib.parse import unquote
import importer as m
import audit_b04_replay as a
import bind_semantic_reviews as b
Q2="Q2_ANNOTATED_INCOMPLETE"
RECOVERY="f1891aa7f2e91a1b7a18e227d0529b8fe390c3ad6451cede47d262b8e76edfe9"
def derive(p):
    start=p.get("auction_start")
    if not start or not p.get("auction_pbn"):return None
    a.require(start in a.SEATS and len(start)==1,"auction start")
    calls=re.sub(r"=\d+=|\$\d+|[!?]+",""," ".join(p["auction_pbn"])).upper().split()
    last=None;team=None;double="";first={}
    for i,c in enumerate(calls):
        seat=a.SEATS[(a.SEATS.index(start)+i)%4]
        if c in ("X","XX"):double=c
        mt=re.fullmatch(r"([1-7])(NT|N|[CDHS])",c)
        if mt:
            strain="NT" if mt[2]=="N" else mt[2];last=mt[1]+strain;team=a.SEATS.index(seat)%2;first.setdefault((team,strain),seat);double=""
    a.require(last is not None,"no contract bid")
    result={"contract":last+double,"declarer":first[(team,last[1:])]}
    # Expand AP into the required final number of passes, then use strict auction validator.
    if "AP" in calls:
        a.require(calls[-1]=="AP" and calls.count("AP")==1,"invalid AP")
        calls.pop(); trailing=0
        for c in reversed(calls):
            if c not in ("PASS","P"):break
            trailing+=1
        a.require(trailing<3,"AP after auction end")
        calls+=["PASS"]*(3-trailing)
    a.auction_check({**p,**result,"auction_pbn":[" ".join(calls)]})
    for k,v in result.items():a.require(not p.get(k) or p[k]==v,"explicit tag conflicts with auction")
    return result
def inspect_source(root,row,cache):
    name=unquote(row["source_url"].rsplit("/",1)[-1]);a.require(Path(name).name==name,"source filename")
    if name not in cache:
        raw=(root/"realbridge"/name).read_bytes();a.require(len(raw)<=m.MAX_BYTES,"size")
        try:decoded=raw.decode("utf-8-sig")
        except UnicodeDecodeError:decoded=raw.decode("latin1")
        cache[name]=(m.digest(raw),list(m.parse_pbn(decoded)))
    sha,records=cache[name];a.require(sha==row["source_file_sha256"],"source hash")
    ordinal=int(row["id"].rsplit("-",1)[1]);a.require(1<=ordinal<=len(records),"ordinal")
    rec=records[ordinal-1];t=rec["tags"];h,f=m.canonical_deal(t["Deal"]);p=row["public_context"]
    a.require(h==row["hands_shdc"] and f==row["family"] and t.get("Board")==row["source_board"],"source identity")
    a.require("\n".join(rec["comments"]).strip()==row["commentary_private"],"commentary")
    a.require((t.get("Auction") or None)==p["auction_start"] and rec["auction"]==p["auction_pbn"],"auction mismatch")
    a.require((t.get("Contract","").upper() or None)==p["contract"] and (t.get("Declarer","").upper() or None)==p["declarer"],"tag mismatch")
    a.require(not rec["play"] and not t.get("Play") and not t.get("Result"),"unexpected recorded play")
    derived=None;error=None
    try:derived=derive(p)
    except ValueError as exc:error=str(exc)
    return {"id":row["id"],"family":f,"source_file_sha256":sha,"source_ordinal":ordinal,"source_context":{"contract":p["contract"],"declarer":p["declarer"],"opening_lead":p["opening_lead"]},"auction_derived_context":derived,"auction_error":error,"recorded_play_status":"NO_RECORDED_SEQUENCE","source_record_verified":True}
def bind(note,row,ev,context):
    a.require(note["id"]==row["id"]==ev["id"]==context["id"],"id mismatch")
    a.require(row["curation"]["review_queue"]==Q2 and row["rights_status"]=="LOCAL_RESEARCH_ONLY" and row["training_eligible"] is False and row["publish_eligible"] is False,"scope/rights")
    a.require(context["source_record_verified"] and context["family"]==row["family"] and ev["family"]==row["family"],"identity")
    source=row["commentary_private"];a.require(m.digest(source.encode())==ev["source_commentary_sha256"],"commentary hash")
    byid={s["segment_id"]:s for s in ev["segments"] if s["kind"]=="SOURCE_NARRATIVE"}
    def refs(ids):
        a.require(isinstance(ids,list) and ids and len(set(ids))==len(ids),"refs")
        result=[]
        for i in ids:
            a.require(type(i)==int and i in byid,"unknown segment")
            s=byid[i];a.require(m.digest(source[s["start"]:s["end"]].encode())==s["evidence_sha256"],"segment hash")
            result.append({"segment_id":i,"start":s["start"],"end":s["end"],"sha256":s["evidence_sha256"]})
        return result
    scenario=note["teaching_context"];contract=scenario["contract"];dec=scenario["declarer"]
    a.require(re.fullmatch(r"[1-7](NT|[SHDC])(XX|X)?",contract) and dec in a.SEATS and len(dec)==1,"scenario")
    expected=context["auction_derived_context"] or context["source_context"]
    for k in ("contract","declarer"):a.require(not expected.get(k) or scenario[k]==expected[k],"scenario conflicts with source")
    lead=scenario.get("suggested_opening_lead");leader=a.SEATS[(a.SEATS.index(dec)+1)%4]
    if lead:a.require(re.fullmatch(r"[SHDC][23456789TJQKA]",lead) and lead[1] in row["hands_shdc"][leader].split(".")[a.SUITS.index(lead[0])],"suggested lead not held")
    a.require(note["objective_scope"] in b.TYPES,"scope")
    a.require(isinstance(note["techniques"],list) and bool(note["techniques"]) and len(set(note["techniques"]))==len(note["techniques"]) and all(re.fullmatch(r"[A-Z0-9_]+",t) for t in note["techniques"]),"techniques")
    claims={}
    for k in b.CLAIM_FIELDS:
        text,ids=note["claims"][k];a.require(isinstance(text,str) and text.strip(),"empty claim")
        claims[k]={"text_zh_TW":text,"evidence":refs(ids),"status":"CHATGPT_INTERPRETATION_REQUIRES_VALIDATION"}
    for k in ("generation_hypothesis","review_caveat"):a.require(isinstance(note[k],str) and note[k].strip(),"empty hypothesis/caveat")
    return {"id":row["id"],"family":row["family"],"source_id":row["source_id"],"source_file_sha256":context["source_file_sha256"],"source_commentary_sha256":ev["source_commentary_sha256"],"context":context,"teaching_context":{**scenario,"evidence":refs(scenario["segment_ids"]),"status":"SOURCE_TEACHING_SCENARIO_NOT_HISTORICAL_PLAY"},"technique_candidates":note["techniques"],"claims":claims,"objective_scope":note["objective_scope"],"generation_hypothesis":note["generation_hypothesis"],"review_caveat":note["review_caveat"],"review_status":"CHATGPT_SOURCE_REVIEWED_NOT_ENGINE_VERIFIED","solver_verified":False,"single_dummy_verified":False,"expert_certified":False,"training_eligible":False,"publish_eligible":False}
def run(root):
    o=root/"knowledge_c04b_chatgpt";raw=(root/"organized_v1/corpus_5000_curated.jsonl").read_bytes();ev=(root/"knowledge_c04_v1/lesson_evidence_689.jsonl").read_bytes()
    a.require(a.digest(raw)==b.BASE and a.digest(ev)==b.EVIDENCE,"pinned baseline")
    a.require(a.digest((o/"b04_cumulative_reviews.private.jsonl").read_bytes())==a.CHECKPOINT and a.digest((o/"b04_recovery_reviews.private.jsonl").read_bytes())==RECOVERY,"B04 changed")
    rows={r["id"]:r for r in map(json.loads,raw.splitlines()) if r["curation"]["review_queue"]==Q2};es={r["id"]:r for r in map(json.loads,ev.splitlines())}
    a.require(len(rows)==232 and len({r["family"] for r in rows.values()})==232,"Q2 count")
    cache={};contexts={k:inspect_source(root,r,cache) for k,r in rows.items()}
    notes=[n for f in sorted(o.glob("b05_part*_notes.private.json")) for n in json.loads(f.read_bytes())]
    a.require(len(notes)==len({n["id"] for n in notes}),"duplicate review")
    records=[bind(n,rows[n["id"]],es[n["id"]],contexts[n["id"]]) for n in notes]
    cpay=b"".join(a.canonical(r)+b"\n" for r in contexts.values());rpay=b"".join(a.canonical(r)+b"\n" for r in records)
    count=lambda vals:dict(collections.Counter(vals))
    report={"q2_scope":232,"raw_sources_verified":len(contexts),"source_files":len(cache),"no_recorded_play":len(contexts),"explicit_contract_declarer":sum(bool(r["source_context"]["contract"] and r["source_context"]["declarer"]) for r in contexts.values()),"auction_derived":sum(bool(r["auction_derived_context"]) for r in contexts.values()),"auction_errors":count(r["auction_error"] for r in contexts.values() if r["auction_error"]),"no_auction":sum(not rows[k]["public_context"]["auction_pbn"] for k in rows),"q2_reviewed":len(records),"q2_pending":232-len(records),"cumulative_semantic_reviews":421+len(records),"q1_replay_supplement":36,"claim_count":sum(len(r["claims"]) for r in records),"evidence_links":sum(len(c["evidence"]) for r in records for c in r["claims"].values()),"objective_scope":count(r["objective_scope"] for r in records),"context_sha256":a.digest(cpay),"review_sha256":a.digest(rpay),"baseline_sha256":b.BASE,"b04_sha256":a.CHECKPOINT,"b04_recovery_sha256":RECOVERY,"solver_verified":0,"single_dummy_verified":0,"expert_certified":0,"training_eligible":0,"publish_eligible":0}
    m.atomic(o/"b05_context_audit.private.jsonl",cpay);m.atomic(o/"b05_reviews.private.jsonl",rpay);m.atomic(o/"b05_summary.json",a.canonical(report)+b"\n")
    print(json.dumps(report))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);run(p.parse_args().out)
