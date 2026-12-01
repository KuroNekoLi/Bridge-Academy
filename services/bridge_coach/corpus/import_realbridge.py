"""RealBridge public teacher PBN importer; private local research only."""
import collections
import json
import re
import sys
import urllib.request
import urllib.error
import urllib.parse
from pathlib import Path
import importer as m

BASE="https://realbridge.online/assets/documents/teacher-resources/"
PAGE="https://realbridge.online/teacher-resources/"
NEW="New Style PBN Commentary Imposed Actions etc/"
ADD=NEW+"2023 Additions/"
SOURCES={
 "Set 1 - Slam MB and B.pbn":("Set 1 - Slam MB and B.pbn","DECLARER_LESSON"),
 "Set 2 - 8 more slam hands.pbn":("Set 2 - 8 more slam hands.pbn","DECLARER_LESSON"),
 "Eddie Kantar Bridge 13 Deals.pbn":(NEW+"Eddie Kantar Bridge 13 Deals.pbn","DECLARER_LESSON"),
 "boot-camp-april-2023-v2.pbn":(ADD+"BOOT camp 2 and 3/boot-camp-april-2023-v2.pbn","DECLARER_LESSON"),
 "sept-boot-camp-modified-final-v2.pbn":(ADD+"BOOT camp 2 and 3/sept-boot-camp-modified-final-v2.pbn","DECLARER_LESSON"),
 "boot-camp-may-2024.pbn":(ADD+"BOOT camp 2 and 3/boot-camp-may-2024.pbn","DECLARER_LESSON"),
 "RealBridge 16 Basic Intermediate v2.pbn":(NEW+"RealBridge 16 Basic Intermediate v2.pbn","GENERAL_PRACTICE_WITH_PLAY"),
 "8-slam-zone.pbn":(ADD+"8-slam-zone.pbn","GENERAL_PRACTICE_WITH_PLAY"),
 "220908124523BAMSA26Boards_fullVersionBaseline.pbn":(NEW+"220908124523BAMSA26Boards_fullVersionBaseline.pbn","ANNOTATED_COMPETITION_REFERENCE"),
 "2022 Lords Vs Commons.pbn":(NEW+"2022 Lords Vs Commons.pbn","ANNOTATED_COMPETITION_REFERENCE"),
 "2021 Lords v Commons.pbn":(NEW+"2021 Lords v Commons.pbn","ANNOTATED_COMPETITION_REFERENCE"),
 "english-bridge-union-sims-april-2023.pbn":(ADD+"english-bridge-union-sims-april-2023.pbn","ANNOTATED_COMPETITION_REFERENCE"),
 "20230727-deal.pbn":(ADD+"20230727-deal.pbn","ANNOTATED_COMPETITION_REFERENCE"),
 "230509 Educational Foundation Fundraiser.pbn":("Ed Foundation/230509 Educational Foundation Fundraiser.pbn","ANNOTATED_COMPETITION_REFERENCE"),
 "Educational Foundation Fundraiser -spark!-2024.pbn":("Ed Foundation/Educational Foundation Fundraiser -spark!-2024.pbn","ANNOTATED_COMPETITION_REFERENCE"),
 "ACBL-Educational Foundation Fundraiser-250721-hands-and-commentary.pbn":("Ed Foundation/ACBL-Educational Foundation Fundraiser-250721-hands-and-commentary.pbn","ANNOTATED_COMPETITION_REFERENCE")
}
RIGHTS={"research_download":True,"training":False,"public_redistribution":False,
        "evidence_url":PAGE,"scope":"Official teaching downloads, free for lessons. Local study only; AI training and redistribution not granted by this importer."}
PLAY=re.compile(r"\b(?:declarer|finesse|ruff(?:s|ed|ing)?|top tricks|winners?|losers?|entries|endplay|squeeze|hold[ -]up|duck(?:ing)?|establish(?:ing)?|cash(?:es|ing)?|draw(?:ing)? (?:the )?trumps?|play plan)\b",re.I)

def normalized(rec,name,sha,ordinal):
    tags=rec["tags"]
    hands,family=m.canonical_deal(tags["Deal"])
    comments="\n".join(rec["comments"]).strip()
    role=SOURCES[name][1]
    signals=sorted({x.group(0).lower() for x in PLAY.finditer(comments)})
    if not signals:
        raise ValueError("no play-related commentary")
    declarer=tags.get("Declarer","").upper()
    declarer=declarer if len(declarer)==1 and declarer in m.SEATS else None
    contract=tags.get("Contract","").upper()
    contract=contract if re.fullmatch(r"[1-7](?:NT|[SHDC])(?:XX|X)?",contract) else None
    leader=m.SEATS[(m.SEATS.index(declarer)+1)%4] if declarer else None
    lead=None
    if leader and tags.get("Play","").upper()==leader and rec["play"]:
        token=rec["play"][0].split()[0].upper()
        if re.fullmatch(r"[SHDC][AKQJT2-9]",token):
            if token[1] not in hands[leader].split(".")[m.SUITS.index(token[0])]:
                raise ValueError("explicit lead not held")
            lead=token
    return {"schema_version":1,"id":"REAL-"+m.digest(name.encode())[:10]+"-"+str(ordinal).zfill(3),
            "source_id":"realbridge-teacher-resources","source_url":BASE+urllib.parse.quote(SOURCES[name][0]),
            "source_file_sha256":sha,"source_board":tags.get("Board"),"kind":"FULL_DEAL",
            "material_role":role,"family":family,"hands_shdc":hands,"public_context":{
            "contract":contract,"declarer":declarer,"dealer":tags.get("Dealer") or None,
            "vulnerability":tags.get("Vulnerable") or None,"auction_start":tags.get("Auction") or None,
            "auction_pbn":rec["auction"],"opening_lead":lead,"opening_leader":leader},
            "source_skill_path":None,"source_difficulty":None,"play_evidence":signals,
            "commentary_private":comments,"validation_status":"STRUCTURE_CHECKED",
            "solver_status":"NOT_RUN","rights_status":"LOCAL_RESEARCH_ONLY","training_eligible":False,
            "publish_eligible":False,"split":"UNASSIGNED","review_required":True}

def fetch(name,folder,offline):
    rel,_=SOURCES[name]
    path=folder/name
    if path.exists():
        if path.stat().st_size>m.MAX_BYTES:raise ValueError("cached file too large")
        return path.read_bytes()
    if offline:raise FileNotFoundError(name)
    if not RIGHTS["research_download"]:raise PermissionError("research download not allowed")
    opener=urllib.request.build_opener(m.NoRedirect)
    with opener.open(BASE+urllib.parse.quote(rel),timeout=20) as r:raw=r.read(m.MAX_BYTES+1)
    if not raw or len(raw)>m.MAX_BYTES:raise ValueError("invalid file size")
    m.atomic(path,raw)
    return raw

def run(out,target=500,offline=False):
    # Rebuild Baker first from immutable source, then dedupe globally across sources.
    m.run(out,target,offline)
    baker_report=json.loads((out/"report.json").read_text())
    rows=[json.loads(line) for line in (out/"declarer_material.jsonl").read_text().splitlines() if line]
    seen={r["family"] for r in rows}
    per=[]
    for name in SOURCES:
        stats=collections.Counter(); rejected=collections.Counter()
        try:
            raw=fetch(name,out/"realbridge",offline)
            try: data=raw.decode("utf-8-sig")
            except UnicodeDecodeError:data=raw.decode("latin-1")
            parsed=list(m.parse_pbn(data))
        except (OSError,ValueError) as e:
            per.append({"file":name,"status":"ERROR","reason":type(e).__name__})
            continue
        sha=m.digest(raw)
        for i,rec in enumerate(parsed,1):
            stats["parsed"]+=1
            try: row=normalized(rec,name,sha,i)
            except (ValueError,KeyError) as e:
                stats["rejected"]+=1;rejected[str(e)]+=1;continue
            if row["family"] in seen:
                stats["duplicate"]+=1;continue
            seen.add(row["family"]);rows.append(row);stats["imported"]+=1
        per.append({"file":name,"sha256":sha,"status":"PROCESSED",**stats,"reasons":dict(rejected)})
    counts=collections.Counter(r["material_role"] for r in rows)
    by_source=collections.Counter(r["source_id"] for r in rows)
    complete=sum(bool(r["public_context"]["contract"] and r["public_context"]["declarer"]) for r in rows)
    report={"schema_version":1,"target":target,"imported":len(rows),"target_met":len(rows)>=target,
            "unique_rotation_families":len(seen),"structure_checked":len(rows),"by_source":dict(by_source),
            "material_roles":dict(counts),"explicit_contract_and_declarer":complete,
            "missing_contract_or_declarer":len(rows)-complete,"solver_verified":0,"training_eligible":0,
            "publish_eligible":0,"baker":baker_report,"realbridge":{"rights":RIGHTS,"files":per},
            "limits":"Local research records, including annotated competition references. Play relevance is a heuristic, not expert certification; no inferred contract; no solver replay or AI training."}
    payload="".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows).encode()
    report["jsonl_sha256"]=m.digest(payload)
    m.atomic(out/"all_declarer_material.jsonl",payload)
    m.atomic(out/"combined_report.json",(json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(json.dumps({k:v for k,v in report.items() if k not in ("baker","realbridge")},ensure_ascii=False))
    return 0 if report["target_met"] else 2

if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--offline",action="store_true")
    ap.add_argument("--target",type=int,default=500)
    a=ap.parse_args()
    if a.target<1:ap.error("target must be positive")
    sys.exit(run(a.out,a.target,a.offline))
