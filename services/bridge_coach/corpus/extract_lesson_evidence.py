"""C04 offline source-evidence extraction. No generated or certified play strategy."""
import argparse, collections, csv, hashlib, io, json, re, sqlite3, sys
from pathlib import Path
import importer as m

VERSION=1
BASE_HASH="1d70b0256ce1614333fa7f1e92468686f660cb0f0c24a33ca356dda95ea196d9"
DIRECTIVE=re.compile(r"\[(?:show(?:cards)?|hide(?:cards)?|play|next|clear-commentary|choose-card|choose-bid|bid|end|pause|highlight|claim|reset|rotate|datum)(?:\s[^\]\r\n]*)?\]",re.I)
# Split on exact paragraph boundaries; preserve offsets into the original commentary.
BOUNDARY=re.compile(r"(?:\r?\n[ \t]*){2,}")
HTML=re.compile(r"</?[a-zA-Z][^>]*>")
PATTERNS={
 "OBJECTIVE":r"\b(?:top tricks|sure tricks|need (?:\w+ )?tricks?|(?:win|make|take) (?:\d+|nine|ten|eleven|twelve|thirteen) tricks|(?:one|two|three|four|[1-4]) (?:certain |potential )?losers?|cannot afford|contract|target)\b",
 "STRATEGY_CANDIDATE":r"\b(?:win(?:ning)?|lead(?:ing)?|play(?:ing)?|cash(?:ing)?|draw(?:ing)?|ruff(?:ing)?|duck(?:ing)?|finess(?:e|ing)|unblock(?:ing)?|establish(?:ing)?|knock out|discard(?:ing)?|preserve|retain|hold up|throw[ -]in|squeeze|cross[ -]ruff|reach dummy|enter dummy)\b",
 "CONDITION_CANDIDATE":r"\b(?:if|unless|provided|assuming|when|whenever|as long as|in case|breaks?|split|distribution|singleton|doubleton|void|entry|entries|dangerous hand)\b|\b[0-9]\s*[-–]\s*[0-9]\b",
 "DEFENSE_CANDIDATE":r"\b(?:defen(?:[cs]e|sive|ders?|ding)|opponents?|(?:east|west|north|south) (?:leads?|returns?|switches?|covers?|discards?|ducks?|ruffs?|wins?|takes?)|(?:cover|return|switch|counterplay))\b",
 "ERROR_WARNING_CANDIDATE":r"\b(?:trap|mistake|error|wrong|avoid|do not|don't|never|too early|too late|would fail|will fail|go(?:es)? down|los(?:e|es|ing) the contract|cannot afford|unnecessary|danger|risk)\b",
 "ALTERNATIVE_CANDIDATE":r"\b(?:alternativ(?:e|ely)|instead|either|otherwise|another (?:line|way|chance)|both chances|could|may choose|rather than|or)\b",
 "BIDDING_CONTEXT":r"\b(?:bid(?:s|ding)?|rebid|open(?:s|ing)? (?:[1-7]|one|two|three)|overcall|raise|response|pass(?:es)?|double(?:s|d)?|convention|forcing)\b",
 "OUTCOME_CANDIDATE":r"\b(?:makes?|made|go(?:es)? down|went down|trick total|claim(?:s|ed)?|success|fail(?:s|ed)?|result|imps?|matchpoints?)\b",
 "TEACHING_PROMPT":r"\b(?:make a plan|click next|ask (?:everyone|them|students)|discuss|what (?:do|would|should|to)|which card|how (?:do|would|should)|can you|try to|get them to)\b"
}
COMPILED={k:re.compile(v,re.I) for k,v in PATTERNS.items()}
CONTRACT_TEXT=re.compile(r"\b([1-7])\s*(NT|\\[SHDC]|[SHDC])\s+by\s+(North|East|South|West)\b|\b(North|East|South|West)\s+(?:is to play|plays?|will play|is playing)\s+([1-7])\s*(NT|\\[SHDC]|[SHDC])\b",re.I)
LEAD_TEXT=re.compile(r"\b(North|East|South|West|[NESW])\s+(?:on lead\s*:|leads?\s+(?:the\s+)?)\s*\\?([SHDC])\s*(10|[AKQJT2-9])\b",re.I)
DIAGRAM_LINE=re.compile(r"^\s*(?:Board\s+\d+\s+)?(?:[NESW]/(?:ALL|NONE|-|NS|EW)\s+)?\\[SHDC]\s+[AKQJT0-9 -]+(?:\s+\\[SHDC]\s+[AKQJT0-9 -]+)?\s*$",re.I)

def segment_type(text):
    if DIRECTIVE.fullmatch(text):return "INTERACTIVE_DIRECTIVE"
    clean=HTML.sub("",text).strip()
    if not clean or re.fullmatch(r"[-=_\s]+",clean):return "FORMAT_ONLY"
    lines=[x for x in clean.splitlines() if x.strip()]
    if lines and all(DIAGRAM_LINE.fullmatch(x) for x in lines):return "CARD_DIAGRAM"
    return "SOURCE_NARRATIVE"

def segments(text):
    bounds=[]
    start=0
    # Split teaching control tokens without treating their payload as an actual play record.
    for hit in DIRECTIVE.finditer(text):
        bounds.append((start,hit.start()))
        bounds.append((hit.start(),hit.end()))
        start=hit.end()
    bounds.append((start,len(text)))
    out=[]
    for a,b in bounds:
        cursor=a
        for hit in BOUNDARY.finditer(text,a,b):
            emit(out,text,cursor,hit.start())
            cursor=hit.end()
        emit(out,text,cursor,b)
    return out

def emit(out,text,a,b):
    while a<b and text[a].isspace():a+=1
    while b>a and text[b-1].isspace():b-=1
    if a==b:return
    value=text[a:b];kind=segment_type(value)
    clean=HTML.sub(" ",value).replace(r"\n"," ")
    categories=[] if kind!="SOURCE_NARRATIVE" else [k for k,p in COMPILED.items() if p.search(clean)]
    if not categories and kind=="SOURCE_NARRATIVE":categories=["OTHER_NARRATIVE"]
    out.append({"segment_id":len(out)+1,"start":a,"end":b,"kind":kind,"categories":categories,
                "evidence_sha256":m.digest(value.encode("utf-8"))})

def script_candidates(text, ss):
    """Extract source-declared commands, not actual game events or legal solutions."""
    result=[]
    for seg in ss:
        if seg["kind"]!="INTERACTIVE_DIRECTIVE":continue
        value=text[seg["start"]:seg["end"]]
        parts=value[1:-1].split(maxsplit=1)
        command=parts[0];arg=parts[1] if len(parts)>1 else ""
        command=command.lower()
        item={"segment_id":seg["segment_id"],"command":command,
              "status":"SOURCE_SCRIPT_ONLY_UNVERIFIED"}
        if command in ("play","showcards"):
            item["seat_card_mentions"]=[{"seat":x[1],"card":x[2]+("T" if x[3]=="10" else x[3])}
                for x in re.finditer(r"\b([NESW]):([SHDC])(10|[AKQJT2-9])\b",arg.upper())]
        elif command=="choose-card":
            item["card_mentions"]=[x[1]+("T" if x[2]=="10" else x[2])
                for x in re.finditer(r"\b([SHDC])(10|[AKQJT2-9])\b",arg.upper())]
        result.append(item)
    return result

def context_candidates(text):
    calls=[];leads=[]
    for x in CONTRACT_TEXT.finditer(text):
        level,strain,seat=(x[1],x[2],x[3]) if x[1] else (x[5],x[6],x[4])
        calls.append({"contract":level+strain.replace("\\","").upper(),"declarer":seat[0].upper(),"start":x.start(),"end":x.end()})
    for x in LEAD_TEXT.finditer(text):
        leads.append({"leader":x[1][0].upper(),"card":x[2].upper()+("T" if x[3]=="10" else x[3].upper()),"start":x.start(),"end":x.end()})
    return {"contract_declarer_mentions":calls,"lead_mentions":leads}

def extract(row):
    text=row["commentary_private"];ss=segments(text);ctx=row["public_context"]
    historical=row["material_role"] in ("ANNOTATED_COMPETITION_REFERENCE","ANNOTATED_ELITE_COMPETITION")
    style="HISTORICAL_OR_MIXED_REPORT" if historical else ("SCRIPTED_LESSON" if row["source_id"]=="baker-bridge" else "TEACHER_NOTES")
    grouped={k:[s["segment_id"] for s in ss if k in s["categories"]] for k in COMPILED}
    ctxc=context_candidates(text)
    unique_calls={(c["contract"],c["declarer"]) for c in ctxc["contract_declarer_mentions"]}
    unique_leads={(c["leader"],c["card"]) for c in ctxc["lead_mentions"]}
    flags=[]
    if len(unique_calls)>1:flags.append("MULTIPLE_CONTRACT_MENTIONS")
    if len(unique_leads)>1:flags.append("MULTIPLE_LEAD_MENTIONS")
    if ctx.get("contract") and ctx.get("declarer") and unique_calls and (ctx["contract"],ctx["declarer"]) not in unique_calls:flags.append("CONTRACT_MENTION_MISMATCH")
    if ctx.get("opening_lead") and ctx.get("opening_leader") and unique_leads and (ctx["opening_leader"],ctx["opening_lead"]) not in unique_leads:flags.append("LEAD_MENTION_MISMATCH")
    if historical:flags.append("HISTORICAL_PLAY_NOT_OPTIMAL_LABEL")
    if not grouped["STRATEGY_CANDIDATE"]:flags.append("NO_STRATEGY_TEXT_MATCH")
    # Every non-whitespace character is represented in exact source spans.
    covered=bytearray(len(text))
    for s in ss:
        a,b=s["start"],s["end"]
        if a>=b or any(covered[a:b]):raise ValueError("overlap or empty span")
        covered[a:b]=b"\x01"*(b-a)
        if m.digest(text[a:b].encode())!=s["evidence_sha256"]:raise ValueError("evidence digest")
    if any(not ch.isspace() and not covered[i] for i,ch in enumerate(text)):
        raise ValueError("uncovered source text")
    return {"schema_version":1,"extraction_version":VERSION,"id":row["id"],"source_id":row["source_id"],
            "family":row["family"],"source_commentary_sha256":m.digest(text.encode()),"source_commentary_chars":len(text),
            "source_style":style,"material_role":row["material_role"],"review_queue":row["curation"]["review_queue"],
            "segments":ss,"script_candidates":script_candidates(text,ss),"candidate_sections":grouped,"context_mentions":ctxc,"review_flags":flags,
            "technique_candidates":row["technique_candidates"],"status":"EVIDENCE_SEGMENTED_REVIEW_REQUIRED",
            "expert_reviewed":False,"solver_verified":False,"single_dummy_verified":False,
            "solution_policy":None,"counterexample_verified":False,"coach_difficulty":None,
            "rights_status":row["rights_status"],"training_eligible":False,"publish_eligible":False}

def run(root):
    base=root/"organized_v1"/"corpus_5000_curated.jsonl";raw=base.read_bytes()
    if m.digest(raw)!=BASE_HASH:raise ValueError("curated baseline changed")
    rows=[json.loads(x) for x in raw.splitlines()]
    if len(rows)!=5000 or len({r["id"] for r in rows})!=5000:raise ValueError("bad baseline")
    annotated=[r for r in rows if (r.get("commentary_private") or "").strip()]
    if len(annotated)!=689 or any(r["rights_status"]!="LOCAL_RESEARCH_ONLY" or r["training_eligible"] or r["publish_eligible"] for r in annotated):raise ValueError("scope/rights changed")
    records=[extract(r) for r in annotated]
    dest=root/"knowledge_c04_v1";dest.mkdir(mode=0o700,exist_ok=True)
    data="".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in records).encode()
    m.atomic(dest/"lesson_evidence_689.jsonl",data)
    # Review index contains only identifiers and evidence locators; full source remains in curated corpus.
    buf=io.StringIO(newline="");w=csv.writer(buf)
    w.writerow(["id","source","queue","style","segments","strategy_candidates","condition_candidates","defense_candidates","error_candidates","alternative_candidates","context_mentions","flags"])
    for r in sorted(records,key=lambda x:(x["review_queue"],x["id"])):
        c=r["candidate_sections"]
        w.writerow([r["id"],r["source_id"],r["review_queue"],r["source_style"],len(r["segments"]),len(c["STRATEGY_CANDIDATE"]),len(c["CONDITION_CANDIDATE"]),len(c["DEFENSE_CANDIDATE"]),len(c["ERROR_WARNING_CANDIDATE"]),len(c["ALTERNATIVE_CANDIDATE"]),sum(map(len,r["context_mentions"].values())),";".join(r["review_flags"])])
    m.atomic(dest/"semantic_review_queue.csv",buf.getvalue().encode("utf-8-sig"))
    count=lambda x:dict(sorted(collections.Counter(x).items()))
    report={"schema_version":1,"phase":"C04","input_sha256":m.digest(raw),"input_records":len(rows),
        "annotated_records":len(records),"remaining_without_commentary":len(rows)-len(records),
        "evidence_segmented":len(records),"all_non_whitespace_covered":len(records),
        "segment_count":sum(len(r["segments"]) for r in records),
        "segments_by_kind":count(s["kind"] for r in records for s in r["segments"]),
        "script_command_counts":count(x["command"] for r in records for x in r["script_candidates"]),
        "records_with_script_cards":sum(any(x.get("seat_card_mentions") or x.get("card_mentions") for x in r["script_candidates"]) for r in records),
        "by_source":count(r["source_id"] for r in records),"by_style":count(r["source_style"] for r in records),
        "by_queue":count(r["review_queue"] for r in records),
        "records_with_category":{k:sum(bool(r["candidate_sections"][k]) for r in records) for k in COMPILED},
        "segments_by_category":{k:sum(len(r["candidate_sections"][k]) for r in records) for k in COMPILED},
        "review_flags":count(f for r in records for f in r["review_flags"]),
        "records_with_contract_mentions":sum(bool(r["context_mentions"]["contract_declarer_mentions"]) for r in records),
        "records_with_lead_mentions":sum(bool(r["context_mentions"]["lead_mentions"]) for r in records),
        "expert_reviewed":0,"verified_solutions":0,"verified_counterexamples":0,"training_eligible":0,"publish_eligible":0,
        "output_sha256":m.digest(data),"limits":"Deterministic source-span segmentation and heuristic candidate routing only; no model/LLM, individual expert interpretation, DDS, single-dummy verification, context repair or difficulty calibration. Candidate categories can include defense, negated and historical mentions. No source prose exported to Git."}
    m.atomic(dest/"c04_report.json",(json.dumps(report,sort_keys=True,indent=2)+"\n").encode())
    print(json.dumps(report,ensure_ascii=False))
    return 0

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--out",type=Path,required=True)
    sys.exit(run(a.parse_args().out))
