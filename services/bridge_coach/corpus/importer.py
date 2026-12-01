"""Rights-gated Baker Bridge PBN research importer. No solver or training claims."""
from __future__ import annotations
import argparse, collections, hashlib, json, re, sys, time, urllib.error, urllib.request
from pathlib import Path

REV = "37c8c66fda0ac45d0bebe0e7872fc2200b26f6a2"
ROOT = "https://raw.githubusercontent.com/bridge-craftwork/Baker-Bridge/" + REV + "/"
SOURCE = "https://github.com/bridge-craftwork/Baker-Bridge/tree/" + REV
RIGHTS = {"research_download": True, "training": False, "public_redistribution": False,
          "evidence": [SOURCE + "/README.md", SOURCE + "/LICENSE",
                       "https://bridge-classroom.com/about.html",
                       "https://bridge-classroom.com/lesson-materials.html"],
          "note": "Upstream publishes teacher PBN exports and states source-owner permission. Unlicense text concerns software; downstream training and republication of lesson commentary are not independently cleared. Keep raw and normalized records local."}
SEATS = "NESW"
SUITS = "SHDC"
RANKS = "AKQJT98765432"
MAX_BYTES = 2_000_000
TAG = re.compile(r'^\s*\[([A-Za-z][A-Za-z0-9_]*)\s+"((?:[^"\\]|\\.)*)"\]\s*$')
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical_deal(deal):
    match = re.fullmatch(r"([NESW]):(.+)", deal.strip().upper())
    if not match:
        raise ValueError("PBN seat prefix missing")
    prefix, body = match.groups()
    hands = body.split()
    if len(hands) != 4:
        raise ValueError("expected four hands")
    out = {}
    cards = set()
    for i, hand in enumerate(hands):
        seat = SEATS[(SEATS.index(prefix)+i)%4]
        parts = hand.split(".")
        if len(parts) != 4 or sum(map(len,parts)) != 13:
            raise ValueError("bad hand length")
        for suit, part in zip(SUITS,parts):
            for rank in part:
                card = suit+rank
                if rank not in RANKS or card in cards:
                    raise ValueError("invalid or duplicate card")
                cards.add(card)
        out[seat] = ".".join("".join(r for r in RANKS if r in part) for part in parts)
    if len(cards) != 52:
        raise ValueError("not 52 unique cards")
    rotations = [" ".join(out[SEATS[(i+j)%4]] for j in range(4)) for i in range(4)]
    return out, digest(min(rotations).encode())

def parse_pbn(text):
    """Extract PBN tags/comments without treating embedded lesson directives as tags.
    This is a bounded import parser, not a second gameplay/auction authority."""
    rec = None
    comment = []
    in_comment = False
    section = None
    for line in text.splitlines():
        if in_comment:
            before, sep, after = line.partition("}")
            comment.append(before)
            if sep:
                in_comment = False
                if rec is not None:
                    rec["comments"].append("\n".join(comment))
                comment = []
                line = after
            else:
                continue
        if line.lstrip().startswith("%"):
            continue
        if "{" in line:
            line, _, rest = line.partition("{")
            content, sep, rest2 = rest.partition("}")
            if sep:
                if rec is not None:
                    rec["comments"].append(content)
                if rest2.strip():
                    raise ValueError("unsupported content after inline comment")
            else:
                comment = [content]
                in_comment = True
        tag = TAG.fullmatch(line)
        if tag:
            key, value = tag.groups()
            if key == "Event" and rec is not None and "Deal" in rec["tags"]:
                yield rec
                rec = None
            if key == "Board" and rec is not None and "Deal" in rec["tags"]:
                yield rec
                rec = None
            if rec is None:
                rec = {"tags": {}, "comments": [], "auction": [], "play": []}
            rec["tags"][key] = value
            section = key.lower() if key in ("Auction","Play") else None
        elif rec is not None and section and line.strip():
            rec[section].append(line.strip())
    if in_comment:
        raise ValueError("unterminated PBN comment")
    if rec is not None and "Deal" in rec["tags"]:
        yield rec

def normalize(rec, lesson, file_hash, ordinal):
    tags = rec["tags"]
    hands, family = canonical_deal(tags["Deal"])
    declarer = tags.get("Declarer","").upper()
    contract = tags.get("Contract","").upper()
    if not re.fullmatch(r"[1-7](?:NT|[SHDC])(?:XX|X)?",contract) or declarer not in SEATS or len(declarer)!=1:
        raise ValueError("source lacks explicit contract/declarer")
    comments = "\n".join(rec["comments"])
    skill = tags.get("SkillPath","")
    if skill.lower().startswith(("defence/","defense/")) or tags.get("Category","").lower() in ("defense","defence"):
        raise ValueError("defense-only lesson excluded")
    # Source-declared lesson category, not an invented difficulty or technique.
    dedicated = skill.startswith("declarer_play/") or tags.get("Category")=="Declarer Play"
    practice = skill.startswith("practice_deals/") or tags.get("Category")=="Practice Deals"
    # Explicit play teaching indicators; bidding-only text is not admitted.
    evidence = sorted(set(m.group(0).lower() for m in re.finditer(
        r"\[choose-card\b|\[showcards\b|\bmake a plan\b|\bplan the play\b|\bdeclarer play\b|\bhow (?:will|would|should|do) you play\b|\b(?:winner|loser) list\b|\b(?:north|south|east|west) (?:is to play|plays|will play|is playing)\s+[1-7]\b|\b(?:opening lead|first trick|second trick|draw trumps|establish.*suit)\b",comments,re.I)))
    # Mixed material needs actual strong indicators, not just a mention of an opening lead.
    strong = any(re.search(r"choose-card|make a plan|plan the play|declarer play|how .*you play|winner list|loser list",e) for e in evidence)
    if not comments.strip() or (not dedicated and not strong):
        raise ValueError("no explicit declarer-play teaching commentary")
    leader = SEATS[(SEATS.index(declarer)+1)%4]
    lead = None
    # Use first explicit card in a PBN Play section only if its start seat is the LHO.
    if tags.get("Play","").upper()==leader and rec["play"]:
        token=rec["play"][0].split()[0].upper()
        if re.fullmatch(r"[SHDC][AKQJT2-9]",token):
            if token[1] not in hands[leader].split(".")[SUITS.index(token[0])]:
                raise ValueError("explicit lead not held")
            lead=token
    # Baker directives describe visibility, not necessarily the actual lead: do not guess.
    role = "DECLARER_LESSON" if dedicated else "GENERAL_PRACTICE_WITH_PLAY" if practice else "MIXED_BIDDING_PLAY"
    return {"schema_version":1,"id":"BAKER-"+lesson+"-"+str(ordinal).zfill(3),
            "source_id":"baker-bridge","source_revision":REV,
            "source_url":SOURCE+"/bridge-classroom/"+lesson+".pbn",
            "source_board":tags.get("Board"),"source_file_sha256":file_hash,
            "source_version_token":tags.get("VersionToken"),
            "kind":"FULL_DEAL","material_role":role,"family":family,
            "hands_shdc":hands,"public_context":{"contract":contract,"declarer":declarer,
            "dealer":tags.get("Dealer") or None,"vulnerability":tags.get("Vulnerable") or None,
            "auction_start":tags.get("Auction") or None,"auction_pbn":rec["auction"],
            "opening_lead":lead,"opening_leader":leader},
            "source_skill_path":skill or None,"source_difficulty":tags.get("Difficulty") or None,
            "play_evidence":evidence,"commentary_private":comments,
            "validation_status":"STRUCTURE_CHECKED","solver_status":"NOT_RUN",
            "rights_status":"LOCAL_RESEARCH_ONLY","training_eligible":False,
            "publish_eligible":False,"split":"UNASSIGNED"}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("redirect blocked")

def fetch(rel, cache):
    if rel not in ("README.md","LICENSE","bridge-classroom/manifest.json") and not re.fullmatch(r"bridge-classroom/[A-Za-z0-9_-]{1,80}\.pbn",rel):
        raise ValueError("source outside allowlist")
    dest=cache/rel
    if dest.exists():
        if dest.stat().st_size > MAX_BYTES:
            raise ValueError("cached file too large")
        return dest.read_bytes()
    if not RIGHTS["research_download"]:
        raise PermissionError("research download not allowed")
    opener=urllib.request.build_opener(NoRedirect)
    request=urllib.request.Request(ROOT+rel,headers={"User-Agent":"BridgeAcademy-Research-Importer/1.0"})
    with opener.open(request,timeout=15) as response:
        raw=response.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES or not raw:
        raise ValueError("source size invalid")
    dest.parent.mkdir(parents=True,exist_ok=True)
    atomic(dest,raw)
    time.sleep(0.25)
    return raw

def atomic(path, raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_bytes(raw)
    temp.replace(path)

def run(out, target, offline=False):
    cache=out/"raw"
    def read(rel):
        if offline:
            return (cache/rel).read_bytes()
        return fetch(rel,cache)
    # Keep all source material private. Only the public-safe manifest is suitable for git.
    license_text=read("LICENSE")
    readme=read("README.md")
    source_manifest=read("bridge-classroom/manifest.json")
    m=json.loads(source_manifest)
    lessons=m["lessons"]
    order=sorted(lessons,key=lambda k:(0 if lessons[k].get("skillPath","").startswith("declarer_play/") else 1 if lessons[k].get("skillPath","").startswith("practice_deals/") else 2,k))
    counts=collections.Counter()
    per=[]
    rows=[]
    seen=set()
    blocked=False
    for lesson in order:
        if not ID.fullmatch(lesson):
            raise ValueError("invalid lesson id")
        rel="bridge-classroom/"+lesson+".pbn"
        try:
            raw=read(rel)
        except urllib.error.HTTPError as e:
            per.append({"lesson":lesson,"status":"HTTP_"+str(e.code)})
            if e.code in (403,429):
                blocked=True
                break
            continue
        except (OSError,ValueError) as e:
            per.append({"lesson":lesson,"status":"ERROR","reason":type(e).__name__})
            continue
        stats=collections.Counter()
        rejected=collections.Counter()
        sha=digest(raw)
        # PBN sources may be Latin-1; don't silently lose bytes.
        try: source=raw.decode("utf-8-sig")
        except UnicodeDecodeError: source=raw.decode("latin-1")
        try: parsed=list(parse_pbn(source))
        except ValueError as e:
            per.append({"lesson":lesson,"status":"PARSE_ERROR","reason":str(e),"sha256":sha})
            continue
        for i,rec in enumerate(parsed,1):
            stats["parsed"]+=1
            try: row=normalize(rec,lesson,sha,i)
            except (ValueError,KeyError) as e:
                stats["rejected"]+=1
                rejected[str(e)]+=1
                continue
            if row["family"] in seen:
                stats["duplicate"]+=1
                continue
            seen.add(row["family"])
            rows.append(row)
            stats["imported"]+=1
            counts[row["material_role"]]+=1
        per.append({"lesson":lesson,"status":"PROCESSED","sha256":sha,"source_expected":lessons[lesson]["boardCount"],**stats,"reasons":dict(rejected)})
    report={"schema_version":1,"source":SOURCE,"revision":REV,"rights":RIGHTS,
            "source_license_sha256":digest(license_text),"source_readme_sha256":digest(readme),
            "source_manifest_sha256":digest(source_manifest),"source_declared_count":sum(x["boardCount"] for x in lessons.values()),
            "target":target,"imported":len(rows),"target_met":len(rows)>=target,
            "material_roles":dict(counts),"unique_rotation_families":len(seen),
            "structure_checked":len(rows),"solver_verified":0,"training_eligible":0,"publish_eligible":0,
            "blocked":blocked,"files":per,"source_file_count":len(lessons),
            "limits":"Local research only. No Core replay, DDS or single-dummy verification. Mixed lessons counted separately. No raw or normalized data should be committed publicly."}
    payload="".join(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n" for row in rows).encode()
    report["jsonl_sha256"]=digest(payload)
    atomic(out/"declarer_material.jsonl",payload)
    atomic(out/"report.json",(json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(json.dumps({k:v for k,v in report.items() if k!="files"},ensure_ascii=False))
    return 0 if report["target_met"] else 2

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True,help="private output folder outside public repo")
    parser.add_argument("--target",type=int,default=500)
    parser.add_argument("--offline",action="store_true")
    parser.add_argument("--purpose",choices=["research","training","publish"],default="research")
    args=parser.parse_args()
    if args.purpose!="research":
        parser.error("only local research currently cleared")
    if args.target<1:
        parser.error("positive target required")
    return run(args.out,args.target,args.offline)

if __name__=="__main__":
    sys.exit(main())
