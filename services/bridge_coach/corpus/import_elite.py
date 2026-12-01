"""Import archived elite competition play as local research, not certified puzzles."""
import argparse, collections, json, re, sys, time, urllib.request, urllib.parse, urllib.error
from pathlib import Path
import importer as m

REV="baa1b3df9b54d071c155670a85cbb45727c5916c"
ROOT="https://raw.githubusercontent.com/ContractBridge/pbn-files/"+REV+"/"
REPO="https://github.com/ContractBridge/pbn-files/tree/"+REV
PREFIXES=("1998-12th_Cap_Gemini_World_Top_Tournament-ANNOTATED","2000-17th_European_Youth_Team_Championships","2000-Orbis_Bermuda_Bowl","2000-Orbis_Venice_Cup","2000-11th_World_Bridge_Team_Olympiad")
RIGHTS={"research_download":True,"training":False,"publish":False,"note":"Public archive of historical match facts; no explicit dataset license confirmed. Local research only; do not publish source material or use for weight training until reviewed."}
CARD=re.compile(r"[SHDC][AKQJT2-9]")
CONTRACT=re.compile(r"([1-7])(NT|[SHDC])(XX|X)?")

def replay(hands, declarer, contract, play_seat, lines):
    """PBN seat-column order is anchored at opening leader, not each trick's winner."""
    match=CONTRACT.fullmatch(contract)
    if not match or declarer not in m.SEATS or len(declarer)!=1:raise ValueError("bad contract")
    start=m.SEATS[(m.SEATS.index(declarer)+1)%4]
    if play_seat!=start:raise ValueError("play start not opening leader")
    columns=m.SEATS[m.SEATS.index(start):]+m.SEATS[:m.SEATS.index(start)]
    stock={seat:{s+r for s,part in zip(m.SUITS,hand.split(".")) for r in part} for seat,hand in hands.items()}
    trump=match[2];leader=start;tricks=[];partial=[];won=0
    for line in lines:
        # PBN annotations (=n=, !, ?) are not cards.
        line=re.sub(r"=\d+=|[!?]+","",line).strip()
        if not line or line=="*":break
        tokens=line.upper().split()
        if len(tokens)!=4:raise ValueError("invalid trick columns")
        by_seat=dict(zip(columns,tokens))
        order=m.SEATS[m.SEATS.index(leader):]+m.SEATS[:m.SEATS.index(leader)]
        cards=[];missing=False
        for seat in order:
            c=by_seat[seat]
            if c=="-":missing=True;continue
            if missing or not CARD.fullmatch(c):raise ValueError("invalid partial trick")
            if c not in stock[seat]:raise ValueError("card not in remaining hand")
            if cards and c[0]!=cards[0][1][0] and any(x[0]==cards[0][1][0] for x in stock[seat]):raise ValueError("revoke")
            stock[seat].remove(c);cards.append((seat,c))
        if missing:
            partial=cards
            break
        if len(cards)!=4:raise ValueError("incomplete trick")
        led=cards[0][1][0]
        def rank(item):
            c=item[1];return (2 if c[0]==trump else 1 if c[0]==led else 0,-m.RANKS.index(c[1]))
        winner=max(cards,key=rank)[0]
        tricks.append({"leader":leader,"cards":cards,"winner":winner})
        won+=int(m.SEATS.index(winner)%2==m.SEATS.index(declarer)%2)
        leader=winner
    if len(tricks)>13:raise ValueError("too many tricks")
    return tricks,partial,won

def normalize(rec,path,sha,i):
    tags=rec["tags"];hands,family=m.canonical_deal(tags["Deal"])
    contract=tags.get("Contract","").upper();declarer=tags.get("Declarer","").upper()
    match=CONTRACT.fullmatch(contract)
    if not match or len(declarer)!=1 or declarer not in m.SEATS:raise ValueError("contract missing")
    level=int(match[1]);strain=match[2]
    if level < {"NT":3,"S":4,"H":4,"D":5,"C":5}[strain]:raise ValueError("not game or slam")
    result=tags.get("Result","")
    if not result.isdigit() or not 0<=int(result)<=13:raise ValueError("result missing")
    result=int(result)
    tricks,partial,won=replay(hands,declarer,contract,tags.get("Play","").upper(),rec["play"])
    # Annotation is a separate source signal, not automatic expert-level difficulty.
    annotated=path.startswith(PREFIXES[0]+"/") and bool(" ".join(rec["comments"]).strip())
    if len(tricks)<4 and not (annotated and len(tricks)>=1):raise ValueError("insufficient recorded play")
    if not won<=result<=won+13-len(tricks):raise ValueError("result inconsistent with recorded tricks")
    role="ANNOTATED_ELITE_COMPETITION" if annotated else "ELITE_COMPETITION_REPLAY"
    return {"schema_version":1,"id":"ELITE-"+m.digest(path.encode())[:12]+"-"+str(i).zfill(3),
        "source_id":"contractbridge-pbn-archive","source_revision":REV,"source_url":ROOT+urllib.parse.quote(path),
        "source_file_sha256":sha,"source_board":tags.get("Board"),"source_event":path.split("/")[0],
        "source_round":tags.get("Round"),"source_room":tags.get("Room"),"kind":"FULL_DEAL",
        "material_role":role,"family":family,"hands_shdc":hands,
        "public_context":{"contract":contract,"declarer":declarer,"dealer":tags.get("Dealer") or None,
        "vulnerability":tags.get("Vulnerable") or None,"auction_start":tags.get("Auction"),
        "auction_pbn":rec["auction"],"opening_lead":tricks[0]["cards"][0][1],"opening_leader":tricks[0]["leader"]},
        "recorded_tricks":tricks,"recorded_partial":partial,"recorded_result":result,
        "declared_target":level+6,"recorded_declarer_tricks":won,"commentary_private":"\n".join(rec["comments"]) if annotated else None,
        "source_difficulty":None,"difficulty_status":"UNCALIBRATED","validation_status":"RECORDED_PREFIX_REPLAY_CHECKED",
        "solver_status":"NOT_RUN","rights_status":"LOCAL_RESEARCH_ONLY","training_eligible":False,"publish_eligible":False,"split":"UNASSIGNED"}

def fetch(path,folder,offline):
    if not any(path.startswith(x+"/") for x in PREFIXES) or not re.fullmatch(r"[A-Za-z0-9_. /-]+\.[pP][bB][nN]",path) or ".." in Path(path).parts:raise ValueError("path not allowlisted")
    target=folder/path
    if target.exists():
        if target.stat().st_size>m.MAX_BYTES:raise ValueError("cached file too large")
        return target.read_bytes()
    if offline:raise FileNotFoundError(path)
    if not RIGHTS["research_download"]:raise PermissionError("research blocked")
    opener=urllib.request.build_opener(m.NoRedirect)
    with opener.open(ROOT+urllib.parse.quote(path),timeout=15) as r:raw=r.read(m.MAX_BYTES+1)
    if not raw or len(raw)>m.MAX_BYTES:raise ValueError("invalid size")
    m.atomic(target,raw);time.sleep(.25);return raw

def run(out,target,offline,max_files):
    baseline=out/"all_declarer_material.jsonl"
    raw_base=baseline.read_bytes()
    base=[json.loads(x) for x in raw_base.splitlines()]
    seen={r["family"] for r in base}
    if len(seen)!=len(base):raise ValueError("baseline duplicates")
    # Select from fixed archive index in round-robin order to diversify competitions.
    index=out/"competition_index.json"
    if not index.exists():
        index=Path(__file__).with_name("competition_index.json")
    idx=json.loads(index.read_text())
    groups=[sorted(set(x for x in idx if x.startswith(p+"/"))) for p in PREFIXES]
    order=groups[0]+[g[i] for i in range(max(map(len,groups[1:]))) for g in groups[1:] if i<len(g)]
    rows=[];files=[];blocked=False
    for path in order[:max_files]:
        if len(base)+len(rows)>=target:break
        counts=collections.Counter();reject=collections.Counter()
        try:raw=fetch(path,out/"competition",offline)
        except urllib.error.HTTPError as e:
            files.append({"path":path,"status":"HTTP_"+str(e.code)})
            if e.code in (403,429):blocked=True;break
            continue
        except (OSError,ValueError) as e:
            files.append({"path":path,"status":"ERROR","reason":type(e).__name__});continue
        sha=m.digest(raw)
        try:
            try:decoded=raw.decode("utf-8-sig")
            except UnicodeDecodeError:decoded=raw.decode("latin1")
            parsed=list(m.parse_pbn(decoded))
        except ValueError as e:
            files.append({"path":path,"status":"PARSE_ERROR","reason":str(e)});continue
        for i,rec in enumerate(parsed,1):
            counts["parsed"]+=1
            try:r=normalize(rec,path,sha,i)
            except (ValueError,KeyError) as e:counts["rejected"]+=1;reject[str(e)]+=1;continue
            if r["family"] in seen:counts["duplicate"]+=1;continue
            seen.add(r["family"]);rows.append(r);counts["imported"]+=1
        files.append({"path":path,"status":"PROCESSED","sha256":sha,**counts,"reasons":dict(reject)})
        print(path,dict(counts),"cumulative",len(base)+len(rows),flush=True)
    report={"schema_version":1,"source":REPO,"rights":RIGHTS,"baseline_count":len(base),"baseline_sha256":m.digest(raw_base),
            "new_count":len(rows),"cumulative_count":len(base)+len(rows),"target":target,"target_met":len(base)+len(rows)>=target,
            "unique_rotation_families":len(seen),"new_by_event":dict(collections.Counter(r["source_event"] for r in rows)),
            "new_by_role":dict(collections.Counter(r["material_role"] for r in rows)),
            "new_slams":sum(r["declared_target"]>=12 for r in rows),
            "recorded_full_13_tricks":sum(len(r["recorded_tricks"])==13 for r in rows),
            "recorded_prefix_checked":len(rows),"solver_verified":0,"training_eligible":0,"publish_eligible":0,
            "blocked":blocked,"files":files,"limits":"Not 1000 certified high-difficulty puzzles. Match-derived candidates, historical results not optimal strategies. Python replay not Bridge Core. No DDS or single dummy, rights pending."}
    new="".join(json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n" for r in rows).encode()
    report["new_sha256"]=m.digest(new);report["combined_sha256"]=m.digest(raw_base+new)
    m.atomic(out/"elite_competition.jsonl",new);m.atomic(out/"corpus_1000.jsonl",raw_base+new)
    m.atomic(out/"elite_report.json",(json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(json.dumps({k:v for k,v in report.items() if k!="files"},ensure_ascii=False),flush=True)
    return 0 if report["target_met"] else 2

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--out",type=Path,required=True);a.add_argument("--target",type=int,default=1000);a.add_argument("--offline",action="store_true");a.add_argument("--max-files",type=int,default=70)
    args=a.parse_args()
    if not 1<=args.max_files<=100 or args.target<1:a.error("invalid bounds")
    sys.exit(run(args.out,args.target,args.offline,args.max_files))
