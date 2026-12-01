"""BC-CURATE-0001: deterministic offline research corpus organization, not solver certification."""
import argparse, collections, csv, io, json, re, sqlite3, sys, zipfile
from pathlib import Path
from urllib.parse import urlparse, unquote
import importer as m
import import_elite as elite
import import_batch5 as batch5

VERSION=1
TOPICS={
 "elimination_plays":"ELIMINATION_ENDPLAY","entry_management":"ENTRY_MANAGEMENT",
 "suit_establishment":"SUIT_ESTABLISHMENT","finessing":"FINESSE",
 "holdup_plays":"HOLD_UP","squeeze_plays":"SQUEEZE","trump_management":"TRUMP_CONTROL"}
# Text matches are mentions, not verified solutions. No inferred difficulty.
PATTERNS={
 "ELIMINATION_ENDPLAY":r"\b(?:elimination|strip and endplay|end[ -]?play|throw[ -]?in)\b",
 "ENTRY_MANAGEMENT":r"\b(?:entr(?:y|ies)|communication)\b",
 "SUIT_ESTABLISHMENT":r"\b(?:establish(?:ed|ing)? (?:a |the |your |dummy.s )?suit|suit establishment|long suit)\b",
 "FINESSE":r"\b(?:finesse[sd]?|finessing)\b",
 "HOLD_UP":r"\b(?:hold[ -]?up|hold(?:ing)? up|duck(?:ing|ed|s)?)\b",
 "SQUEEZE":r"\b(?:squeez(?:e[sd]?|ing))\b",
 "TRUMP_CONTROL":r"\b(?:trump control|trump management|draw(?:ing)? (?:the )?trumps?|trump reduction)\b",
 "SAFETY_PLAY":r"\bsafety play\b",
 "AVOIDANCE_PLAY":r"\b(?:avoidance play|dangerous hand|danger hand)\b",
 "COMBINING_CHANCES":r"\b(?:combin(?:e|ing) (?:your |the )?chances|combine two chances|multiple chances)\b",
 "UNBLOCKING":r"\bunblock(?:ing|ed)?\b",
 "TIMING":r"\b(?:timing|order of play)\b",
 "RESTRICTED_CHOICE":r"\brestricted choice\b",
 "VACANT_PLACES":r"\bvacant (?:places|spaces)\b",
 "DUMMY_REVERSAL":r"\bdummy reversal\b",
 "CROSSRUFF":r"\bcross[ -]?ruff(?:ing)?\b",
 "TRUMP_COUP":r"\b(?:trump coup|grand coup)\b",
 "DOUBLE_SQUEEZE":r"\bdouble squeeze\b",
 "STRIP_SQUEEZE":r"\bstrip squeeze\b",
 "VIENNA_COUP":r"\bvienna coup\b",
 "GUARD_SQUEEZE":r"\bguard squeeze\b",
 "MORTONS_FORK":r"\bmorton.s fork\b",
 "RUFF_AND_DISCARD":r"\b(?:ruff and discard|ruff and sluff|ruff and slough)\b",
 "CARD_READING":r"\b(?:card reading|count(?:ing)? (?:the )?distribution|discovery play)\b",
 "COUNT_WINNERS_LOSERS":r"\b(?:count(?:ing)? (?:your |the )?(?:winners|losers)|(?:winner|loser) list|top tricks)\b",
 "RUFFING_FINESSE":r"\bruffing finesse\b",
 "FALSECARD":r"\bfalse[ -]?card(?:ing)?\b"}
ROLES={"DECLARER_LESSON","GENERAL_PRACTICE_WITH_PLAY","ANNOTATED_COMPETITION_REFERENCE","ANNOTATED_ELITE_COMPETITION","ELITE_COMPETITION_REPLAY"}

def read_sources(root,rows):
    """Audit exact cached source bytes against declared hashes, no network."""
    result={};archive=root/batch5.ARCHIVE_NAME
    if not archive.is_file() or archive.stat().st_size>30_000_000 or m.digest(archive.read_bytes())!=batch5.ARCHIVE_SHA:
        raise ValueError("missing or changed pinned archive")
    with zipfile.ZipFile(archive) as z:
        entries={e.filename.split("/",1)[1]:e for e in z.infolist() if "/" in e.filename and e.filename.lower().endswith(".pbn")}
        if len(entries)>2000 or sum(e.file_size for e in entries.values())>60_000_000:raise ValueError("archive bounds")
        for row in rows:
            url=row.get("source_url");sid=row.get("source_id")
            if not url or url in result:continue
            parsed=urlparse(url);path=unquote(parsed.path)
            if sid=="baker-bridge":
                fname=Path(path).name;f=root/"raw"/"bridge-classroom"/fname
                raw=f.read_bytes() if f.is_file() and f.stat().st_size<=m.MAX_BYTES else None
            elif sid=="realbridge-teacher-resources":
                f=root/"realbridge"/Path(path).name
                raw=f.read_bytes() if f.is_file() and f.stat().st_size<=m.MAX_BYTES else None
            elif sid=="contractbridge-pbn-archive":
                prefix="/ContractBridge/pbn-files/"+elite.REV+"/"
                member=entries.get(path.removeprefix(prefix)) if path.startswith(prefix) else None
                raw=z.read(member) if member and member.file_size<=m.MAX_BYTES else None
            else:raw=None
            result[url]=m.digest(raw) if raw is not None else None
    return result

def tags_for(row):
    tags={}
    skill=row.get("source_skill_path") or ""
    if skill.startswith("declarer_play/"):
        topic=TOPICS.get(skill.rsplit("/",1)[-1])
        if topic:tags[topic]={"id":topic,"evidence":["SOURCE_LESSON_TOPIC"],"status":"SOURCE_TOPIC_UNVERIFIED"}
    commentary=row.get("commentary_private") or ""
    for key,pattern in PATTERNS.items():
        if re.search(pattern,commentary,re.I):
            if key in tags:tags[key]["evidence"].append("COMMENTARY_KEYWORD")
            else:tags[key]={"id":key,"evidence":["COMMENTARY_KEYWORD"],"status":"MENTION_ONLY_UNVERIFIED"}
    return [tags[k] for k in sorted(tags)]

def validate_replay(row,hands,ctx):
    tricks=row.get("recorded_tricks") or [];partial=row.get("recorded_partial") or []
    if not tricks and not partial:return "NO_RECORDED_PLAY",0
    dec=ctx.get("declarer");contract=ctx.get("contract")
    if dec not in m.SEATS or not contract:raise ValueError("replay lacks contract/declarer")
    start=m.SEATS[(m.SEATS.index(dec)+1)%4]
    cols=m.SEATS[m.SEATS.index(start):]+m.SEATS[:m.SEATS.index(start)]
    def line(cards):
        pairs=dict(cards)
        if len(pairs)!=len(cards) or any(k not in cols for k in pairs):raise ValueError("invalid replay seats")
        return " ".join(pairs.get(seat,"-") for seat in cols)
    lines=[line(t["cards"]) for t in tricks]+([line(partial)] if partial else [])
    verified,tail,won=elite.replay(hands,dec,contract,start,lines)
    # JSON lists and internal tuples are equivalent; stored order/winner must match.
    if json.dumps(verified,sort_keys=True)!=json.dumps(tricks,sort_keys=True) or json.dumps(tail)!=json.dumps(partial):
        raise ValueError("stored replay mismatch")
    if row.get("recorded_declarer_tricks")!=won:raise ValueError("stored trick count mismatch")
    result=row.get("recorded_result")
    if not isinstance(result,int) or not won<=result<=won+13-len(tricks):
        raise ValueError("stored result mismatch")
    first=(tricks[0]["cards"] if tricks else partial)[0][1]
    if ctx.get("opening_lead")!=first:raise ValueError("stored opening lead mismatch")
    return ("FULL_REPLAY_RECHECKED" if len(tricks)==13 else "PREFIX_REPLAY_RECHECKED"),len(tricks)

def curate(row,index,raw_hash,source_hash):
    errors=[];missing=[];ctx=dict(row.get("public_context",{}))
    for field in ("contract","declarer","opening_lead","opening_leader","dealer","vulnerability","auction_start","auction_pbn"):
        ctx.setdefault(field,None)
    for k in ("contract","declarer","opening_lead"):
        if not ctx[k]:missing.append(k)
    if ctx["vulnerability"]=="All":ctx["vulnerability"]="Both"
    if ctx["vulnerability"] not in (None,"None","NS","EW","Both"):errors.append("BAD_VULNERABILITY")
    for k in ("declarer","dealer","opening_leader","auction_start"):
        if ctx[k] is not None and ctx[k] not in tuple(m.SEATS):errors.append("BAD_"+k.upper())
    if ctx["contract"] is not None and not elite.CONTRACT.fullmatch(ctx["contract"]):errors.append("BAD_CONTRACT")
    if ctx["declarer"] in tuple(m.SEATS) and ctx["opening_leader"]!=m.SEATS[(m.SEATS.index(ctx["declarer"])+1)%4]:
        errors.append("OPENING_LEADER_MISMATCH")
    if not row.get("source_file_sha256") or source_hash!=row["source_file_sha256"]:errors.append("SOURCE_HASH_UNVERIFIED")
    hands=row.get("hands_shdc",{});family=row.get("family")
    structure_ok=False;replay_status="NOT_CHECKED";ntricks=0
    try:
        canonical,derived=m.canonical_deal("N:"+" ".join(hands[s] for s in m.SEATS))
        if derived!=family:raise ValueError("family hash mismatch")
        hands=canonical;structure_ok=True
        lead=ctx["opening_lead"];leader=ctx["opening_leader"]
        if lead is not None and (not elite.CARD.fullmatch(lead) or leader not in hands or lead[1] not in hands[leader].split(".")[m.SUITS.index(lead[0])]):
            raise ValueError("lead not held by opening leader")
        replay_status,ntricks=validate_replay(row,hands,ctx)
    except (ValueError,KeyError,TypeError,IndexError) as e:
        errors.append("DATA_VALIDATION:"+str(e))
    role=row.get("material_role")
    if role not in ROLES:errors.append("UNKNOWN_ROLE")
    if row.get("rights_status")!="LOCAL_RESEARCH_ONLY" or row.get("training_eligible") is not False or row.get("publish_eligible") is not False:
        errors.append("RIGHTS_STATE_CHANGED")
    annotated=bool((row.get("commentary_private") or "").strip())
    if errors:queue="Q0_QUARANTINE"
    elif annotated and not missing:queue="Q1_ANNOTATED_COMPLETE"
    elif annotated:queue="Q2_ANNOTATED_INCOMPLETE"
    elif replay_status=="FULL_REPLAY_RECHECKED":queue="Q3_FULL_REPLAY"
    else:queue="Q4_OTHER_RESEARCH"
    out=dict(row)
    out.update({"schema_version":2,"curation_version":VERSION,"hands_shdc":hands,"public_context":ctx,
        "technique_candidates":tags_for(row),"technique_verification":"NOT_VERIFIED",
        "difficulty":{"source_label":row.get("source_difficulty"),"coach_level":None,"status":"UNCALIBRATED"},
        "curation":{"original_line":index,"original_row_sha256":raw_hash,"source_hash_verified":source_hash is not None and source_hash==row.get("source_file_sha256"),
          "original_validation_status":row.get("validation_status"),"structure_rechecked":structure_ok,
          "replay_status":replay_status,"recorded_complete_tricks":ntricks,
          "missing_puzzle_context":missing,"issues":errors,"review_queue":queue,
          "has_commentary":annotated,"official_puzzle_verified":False},
        "training_eligible":False,"publish_eligible":False,"split":"UNASSIGNED"})
    return out

def run(root):
    raw=(root/"corpus_5000.jsonl").read_bytes()
    lines=raw.splitlines();rows=[json.loads(x) for x in lines]
    if len(rows)!=5000 or len({r["id"] for r in rows})!=len(rows) or len({r["family"] for r in rows})!=len(rows):raise ValueError("unexpected baseline or duplicate")
    src=read_sources(root,rows)
    output=root/"organized_v1";output.mkdir(mode=0o700,exist_ok=True)
    ordered=[curate(r,i,m.digest(b),src.get(r.get("source_url"))) for i,(r,b) in enumerate(zip(rows,lines),1)]
    payload="".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in ordered).encode()
    m.atomic(output/"corpus_5000_curated.jsonl",payload)
    counts=lambda vals:dict(sorted(collections.Counter(vals).items()))
    q=counts(r["curation"]["review_queue"] for r in ordered)
    report={"schema_version":1,"curation_version":VERSION,"input_sha256":m.digest(raw),"output_sha256":m.digest(payload),
       "input_count":len(rows),"output_count":len(ordered),"unique_ids":len({r["id"] for r in ordered}),
       "unique_families":len({r["family"] for r in ordered}),"by_source":counts(r["source_id"] for r in ordered),
       "by_role":counts(r["material_role"] for r in ordered),"by_review_queue":q,
       "source_files_checked":len(src),"source_hash_match_rows":sum(r["curation"]["source_hash_verified"] for r in ordered),
       "structure_rechecked":sum(r["curation"]["structure_rechecked"] for r in ordered),
       "replay_status":counts(r["curation"]["replay_status"] for r in ordered),
       "legacy_full_status_corrected":sum(r["curation"]["replay_status"]=="FULL_REPLAY_RECHECKED" and r["validation_status"]=="RECORDED_PREFIX_REPLAY_CHECKED" for r in ordered),
       "missing_context":counts(k for r in ordered for k in r["curation"]["missing_puzzle_context"]),
       "issues":counts(k for r in ordered for k in r["curation"]["issues"]),
       "source_difficulty":counts(r["source_difficulty"] or "UNKNOWN" for r in ordered),
       "source_topic_counts":counts(t["id"] for r in ordered for t in r["technique_candidates"] if "SOURCE_LESSON_TOPIC" in t["evidence"]),
       "mention_counts":counts(t["id"] for r in ordered for t in r["technique_candidates"] if "COMMENTARY_KEYWORD" in t["evidence"]),
       "rows_with_technique_candidates":sum(bool(r["technique_candidates"]) for r in ordered),
       "techniques_verified":0,"calibrated_difficulty":0,"solver_verified":0,"training_eligible":0,"publish_eligible":0,
       "limitations":"Offline Python checks reuse existing parser/replay, not Bridge Core or DDS. Source topics and keyword mentions are not verified methods. No new downloads, no rights changes, no difficulty inference or train/test split."}
    # Private catalog with no source commentary or hand text; JSONL remains the canonical organized material.
    db=output/"catalog.sqlite3";tmp=output/"catalog.sqlite3.tmp"
    if tmp.exists():tmp.unlink()
    con=sqlite3.connect(tmp)
    try:
        con.executescript("CREATE TABLE records(id TEXT PRIMARY KEY,family TEXT UNIQUE,source TEXT,role TEXT,contract TEXT,declarer TEXT,lead TEXT,source_difficulty TEXT,queue TEXT,replay TEXT,commentary INTEGER,line_no INTEGER,byte_offset INTEGER,byte_length INTEGER);CREATE TABLE technique(record_id TEXT REFERENCES records(id),technique TEXT,status TEXT,PRIMARY KEY(record_id,technique));CREATE INDEX queue_idx ON records(queue);CREATE INDEX technique_idx ON technique(technique);")
        offset=0
        for r,b in zip(ordered,payload.splitlines(keepends=True)):
            c=r["public_context"];u=r["curation"]
            con.execute("INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(r["id"],r["family"],r["source_id"],r["material_role"],c["contract"],c["declarer"],c["opening_lead"],r.get("source_difficulty"),u["review_queue"],u["replay_status"],int(u["has_commentary"]),u["original_line"],offset,len(b)))
            con.executemany("INSERT INTO technique VALUES (?,?,?)",[(r["id"],t["id"],t["status"]) for t in r["technique_candidates"]])
            offset+=len(b)
        con.commit()
        if con.execute("PRAGMA integrity_check").fetchone()!=("ok",):raise ValueError("index integrity")
    finally:con.close()
    tmp.replace(db)
    buf=io.StringIO(newline="");w=csv.writer(buf);w.writerow(["id","source","role","contract","declarer","lead","source_difficulty","review_queue","replay_status","missing_context","technique_candidates","issues"])
    for r in sorted(ordered,key=lambda r:(r["curation"]["review_queue"],r["id"])):
        c=r["public_context"];u=r["curation"]
        w.writerow([r["id"],r["source_id"],r["material_role"],c["contract"],c["declarer"],c["opening_lead"],r.get("source_difficulty"),u["review_queue"],u["replay_status"],";".join(u["missing_puzzle_context"]),";".join(t["id"] for t in r["technique_candidates"]),";".join(u["issues"])])
    m.atomic(output/"review_queue.csv",buf.getvalue().encode("utf-8-sig"))
    m.atomic(output/"curation_report.json",(json.dumps(report,indent=2,ensure_ascii=False,sort_keys=True)+"\n").encode())
    print(json.dumps(report,ensure_ascii=False))
    return 0

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--out",type=Path,required=True)
    sys.exit(run(a.parse_args().out))
