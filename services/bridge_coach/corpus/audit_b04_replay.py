"""Replay audit of B04 triaged records; never infer optimality from a recorded play."""
import collections, hashlib, json, re, argparse
from pathlib import Path
SEATS="NESW"; SUITS="SHDC"; RANKS="23456789TJQKA"
BASE="1d70b0256ce1614333fa7f1e92468686f660cb0f0c24a33ca356dda95ea196d9"
CHECKPOINT="fa0f9213bfd6b51651f368db846ec4e6973a115d1a53f1c4cb18ca8dbc6762c0"
def digest(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def require(v,msg):
    if not v:raise ValueError(msg)
def audit(row):
    p=row["public_context"];contract=p["contract"];dec=p["declarer"]
    m=re.fullmatch(r"([1-7])(NT|[SHDC])(XX|X)?",contract)
    require(m and dec in SEATS and len(dec)==1,"invalid contract/declarer")
    trump=m[2];leader=SEATS[(SEATS.index(dec)+1)%4]
    require(p["opening_leader"]==leader,"opening leader mismatch")
    hands={};all_cards=[]
    require(set(row["hands_shdc"])==set(SEATS),"invalid seats")
    for seat,hand in row["hands_shdc"].items():
        parts=hand.split(".");require(len(parts)==4,"invalid hand")
        cards=[s+r for s,part in zip(SUITS,parts) for r in part]
        require(len(cards)==len(set(cards))==13 and all(c[1] in RANKS for c in cards),"invalid cards")
        hands[seat]=set(cards);all_cards+=cards
    require(len(set(all_cards))==52,"duplicate cards")
    tricks=row.get("recorded_tricks",[]);partial=row.get("recorded_partial",[])
    require(len(tricks)<=13 and len(partial)<4 and (len(tricks)<13 or not partial),"invalid length")
    winners=[];decisions=[]
    def consume(cards,leader,trick):
        for i,(seat,card) in enumerate(cards):
            require(seat==SEATS[(SEATS.index(leader)+i)%4],"seat order")
            require(card in hands[seat],"card not held")
            if i==0 and trick==1:require(card==p["opening_lead"],"opening lead mismatch")
            if i and card[0]!=cards[0][1][0]:require(not any(c[0]==cards[0][1][0] for c in hands[seat]),"revoke")
            if SEATS.index(seat)%2==SEATS.index(dec)%2:
                decisions.append({"trick":trick,"position":i+1,"seat":seat,"card":card})
            hands[seat].remove(card)
    for i,t in enumerate(tricks,1):
        require(t["leader"]==leader and len(t["cards"])==4,"trick leader/length")
        cards=t["cards"];consume(cards,leader,i);led=cards[0][1][0]
        def rank(pair):
            c=pair[1];return (2 if c[0]==trump else 1 if c[0]==led else 0,RANKS.index(c[1]))
        winner=max(cards,key=rank)[0];require(winner==t["winner"],"winner mismatch")
        winners.append(winner);leader=winner
    if partial:consume(partial,leader,len(tricks)+1)
    won=sum(SEATS.index(w)%2==SEATS.index(dec)%2 for w in winners)
    result=row.get("recorded_result")
    if tricks:
        require(row.get("recorded_declarer_tricks")==won,"prefix count mismatch")
        require(type(result)==int and won<=result<=won+13-len(tricks),"reported result outside prefix bounds")
        require(not row.get("full_replay") or len(tricks)==13,"full replay flag mismatch")
    complete=len(tricks)==13
    return {"id":row["id"],"source_id":row["source_id"],"contract":contract,"declarer":dec,
       "status":"FULL_REPLAY_LEGAL_RESULT_MATCH" if complete else "LEGAL_PREFIX_RESULT_COMPATIBLE" if tricks else "NO_CARD_SEQUENCE",
       "complete_tricks":len(tricks),"partial_cards":len(partial),"declarer_tricks_in_prefix":won,"reported_result":result,
       "declarer_actions":len(decisions),"play_sha256":digest(canonical({"public_context":p,"hands_shdc":row["hands_shdc"],"recorded_tricks":tricks,"recorded_partial":partial,"recorded_result":result})),
       "source_file_sha256":row.get("source_file_sha256"),"keyword_markers":row.get("play_evidence",[]),
       "solver_verified":False,"single_dummy_verified":False,"training_eligible":False,"publish_eligible":False}
def auction_check(p):
    """Validate the calls, final contract, doubling and first bidder of denomination."""
    start=p["auction_start"];require(start in SEATS and len(start)==1,"auction start")
    calls=re.sub(r"=\d+=|\$\d+|[!?]+",""," ".join(p["auction_pbn"])).upper().split()
    last=None;side=None;double="";passes=0;first={};ended=False
    for i,c in enumerate(calls):
        require(not ended,"calls after auction end")
        seat=SEATS[(SEATS.index(start)+i)%4];team=SEATS.index(seat)%2
        if c in ("PASS","P"):
            passes+=1;ended=passes==(3 if last else 4);continue
        if c=="AP":
            ended=True;continue
        passes=0
        if c in ("X","XX"):
            require(last and ((c=="X" and team!=side and double=="") or (c=="XX" and team==side and double=="X")),"illegal double")
            double=c;continue
        m=re.fullmatch(r"([1-7])(NT|N|[CDHS])",c);require(m,"unsupported auction call")
        strain="NT" if m[2]=="N" else m[2];bid=(int(m[1]),["C","D","H","S","NT"].index(strain))
        require(last is None or bid>last,"nonascending auction")
        last=bid;side=team;double="";first.setdefault((team,strain),seat)
    require(ended and last is not None,"incomplete auction")
    strain=["C","D","H","S","NT"][last[1]]
    require(p["contract"]==str(last[0])+strain+double and p["declarer"]==first[(side,strain)],"auction contract/declarer mismatch")
def source_recovery(root,row,z,cache):
    import importer as m
    import import_elite as elite
    from urllib.parse import unquote,urlparse
    url=row["source_url"];path=unquote(urlparse(url).path);ordinal=int(row["id"].rsplit("-",1)[1])
    if row["source_id"]=="contractbridge-pbn-archive":
        rev=row["source_revision"];rel=path.split("/"+rev+"/",1)[1]
        require(".." not in Path(rel).parts,"invalid source path")
        member="pbn-files-"+rev+"/"+rel
        key=("archive",member)
        if key not in cache:
            info=z.getinfo(member);require(info.file_size<=m.MAX_BYTES,"source size")
            raw=z.read(info);cache[key]=(digest(raw),raw)
    elif row["source_id"]=="realbridge-teacher-resources":
        name=Path(path).name;key=("realbridge",name)
        if key not in cache:
            raw=(root/"realbridge"/name).read_bytes();require(len(raw)<=m.MAX_BYTES,"source size")
            cache[key]=(digest(raw),raw)
    else:raise ValueError("unsupported source")
    sha,raw=cache[key];require(sha==row["source_file_sha256"],"source digest mismatch")
    parsedkey=("parsed",key)
    if parsedkey not in cache:
        try:data=raw.decode("utf-8-sig")
        except UnicodeDecodeError:data=raw.decode("latin1")
        cache[parsedkey]=list(m.parse_pbn(data))
    rec=cache[parsedkey][ordinal-1];tags=rec["tags"];hands,family=m.canonical_deal(tags["Deal"])
    require(hands==row["hands_shdc"] and family==row["family"],"raw deal/family mismatch")
    p=row["public_context"];require(tags.get("Contract","").upper()==p["contract"] and tags.get("Declarer","").upper()==p["declarer"],"raw contract/declarer mismatch")
    require(tags.get("Board")==row["source_board"] and tags.get("Auction")==p["auction_start"] and rec["auction"]==p["auction_pbn"],"raw board/auction mismatch")
    auction_check(p)
    require("\n".join(rec["comments"]).strip()==row["commentary_private"].strip(),"raw commentary mismatch")
    tricks,partial,won=elite.replay(hands,p["declarer"],p["contract"],tags.get("Play","").upper(),rec["play"])
    tricks=json.loads(json.dumps(tricks));partial=json.loads(json.dumps(partial))
    result=int(tags["Result"])
    if row.get("recorded_tricks"):
        require(tricks==row["recorded_tricks"] and partial==row["recorded_partial"] and result==row["recorded_result"] and won==row["recorded_declarer_tricks"],"raw play mismatch")
    recovered=dict(row,recorded_tricks=tricks,recorded_partial=partial,recorded_result=result,recorded_declarer_tricks=won,full_replay=len(tricks)==13)
    a=audit(recovered);a.update(source_file_hash_verified=True,source_record_ordinal=ordinal,auction_verified=True,previously_omitted_play=not bool(row.get("recorded_tricks")) and bool(tricks))
    return a,{"id":row["id"],"public_context":p,"hands_shdc":hands,"recorded_tricks":tricks,"recorded_partial":partial,"recorded_result":result,"play_sha256":a["play_sha256"],"source_file_sha256":sha}
def run(root):
    import importer as m
    import zipfile
    o=root/"knowledge_c04b_chatgpt";raw=(root/"organized_v1/corpus_5000_curated.jsonl").read_bytes()
    require(digest(raw)==BASE,"baseline changed")
    require(digest((o/"b04_cumulative_reviews.private.jsonl").read_bytes())==CHECKPOINT,"checkpoint changed")
    rows={r["id"]:r for r in map(json.loads,raw.splitlines())}
    tri=[n for f in sorted(o.glob("b04_triage*.private.json")) for n in json.loads(f.read_bytes())]
    require(len(tri)==len({n["id"] for n in tri})==36,"triage count")
    results=[];plays=[];cache={}
    with zipfile.ZipFile(root/"competition_archive_baa1b3d.zip") as z:
        for n in tri:
            r=rows[n["id"]]
            try:
                a,play=source_recovery(root,r,z,cache);plays.append(play)
            except (ValueError,KeyError,IndexError,OSError) as e:a={"id":r["id"],"status":"REPLAY_REJECTED","reason":str(e)}
            results.append(a)
    payload=b"".join(canonical(r)+b"\n" for r in results)
    playpayload=b"".join(canonical(r)+b"\n" for r in plays)
    m.atomic(o/"b04_replay_audit.private.jsonl",payload)
    m.atomic(o/"b04_recovered_plays.private.jsonl",playpayload)
    report={"reviewed_baseline":421,"triage_audited":len(results),"statuses":dict(collections.Counter(a["status"] for a in results)),"complete_tricks":sum(a.get("complete_tricks",0) for a in results),"partial_cards":sum(a.get("partial_cards",0) for a in results),"declarer_actions":sum(a.get("declarer_actions",0) for a in results),"source_file_verified":sum(a.get("source_file_hash_verified",False) for a in results),"auction_verified":sum(a.get("auction_verified",False) for a in results),"previously_omitted_play_recovered":sum(a.get("previously_omitted_play",False) for a in results),"audit_sha256":digest(payload),"recovered_play_sha256":digest(playpayload),"baseline_sha256":BASE,"checkpoint_sha256":CHECKPOINT,"promoted":0,"limits":"Local immutable source files, auction and recorded play checked; compatibility is not proof of unrecorded play or optimality. No solver or rights upgrade."}
    m.atomic(o/"b04_replay_audit_summary.json",canonical(report)+b"\n")
    print(json.dumps(report));print([(a["id"],a["status"],a.get("reason")) for a in results])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);run(p.parse_args().out)
