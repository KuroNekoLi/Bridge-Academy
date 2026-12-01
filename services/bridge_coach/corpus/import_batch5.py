"""Fifth batch: bounded, offline import from the pinned public competition archive.
Historical replay is research evidence, not an optimal single-dummy solution.
"""
import argparse, collections, json, re, sys, zipfile
from pathlib import Path, PurePosixPath
import importer as m
import import_elite as elite

REV=elite.REV
ARCHIVE_NAME="competition_archive_baa1b3d.zip"
ARCHIVE_SHA="7011b26be4c3c8f1744d4a5b9431471a37fbdf29e410578c70bcba1806e12e95"
ARCHIVE_URL="https://codeload.github.com/ContractBridge/pbn-files/zip/"+REV
PLAY_WORDS=re.compile(r"\b(?:declarer|finesse|ruff(?:ing|ed|s)?|squeeze|endplay|winners?|losers?|trumps?|entries|hold[ -]up|duck(?:ing)?)\b",re.I)
def eligible_event(path):
    # Explicitly identified competition directories only. Exclude comparison,
    # miscellaneous single boards and older regional/local collections.
    event=path.split("/",1)[0]
    return bool(re.match(r"^(199[6-9]|200[0-2])-",event)) and "/" in path

def quality(row):
    return (bool(row.get("expert_commentary_candidate")),len(row["recorded_tricks"])==13,len(row["recorded_tricks"]),row["declared_target"]>=12)
def normalize(rec,path,sha,i):
    row=elite.normalize(rec,path,sha,i)
    annotated_source="annotat" in path.lower()
    commentary="\n".join(rec["comments"]).strip()
    meaningful=annotated_source and len(commentary)>80 and bool(PLAY_WORDS.search(commentary))
    row["expert_commentary_candidate"]=meaningful
    row["commentary_private"]=commentary if meaningful else None
    row["material_role"]="ANNOTATED_ELITE_COMPETITION" if meaningful else "ELITE_COMPETITION_REPLAY"
    row["full_replay"]=len(row["recorded_tricks"])==13
    row["validation_status"]="FULL_REPLAY_CHECKED" if row["full_replay"] else "RECORDED_PREFIX_REPLAY_CHECKED"
    return row

def run(out,target):
    base_raw=(out/"corpus_1000.jsonl").read_bytes()
    base=[json.loads(line) for line in base_raw.splitlines()]
    known={r["family"] for r in base}
    if len(known)!=len(base):raise ValueError("duplicate baseline")
    archive=out/ARCHIVE_NAME
    if archive.stat().st_size>30_000_000:raise ValueError("archive too large")
    if m.digest(archive.read_bytes())!=ARCHIVE_SHA:raise ValueError("archive digest mismatch")
    candidates={}; stats=collections.Counter(); rejects=collections.Counter(); per=[]
    with zipfile.ZipFile(archive) as z:
        entries=sorted((x for x in z.infolist() if x.filename.lower().endswith(".pbn")),key=lambda x:x.filename)
        if len(entries)>2000 or sum(x.file_size for x in entries)>60_000_000:raise ValueError("archive bounds exceeded")
        for entry in entries:
            parts=PurePosixPath(entry.filename).parts
            if len(parts)<2 or not parts[0].endswith(REV) or ".." in parts or entry.file_size>m.MAX_BYTES:raise ValueError("invalid archive member")
            path="/".join(parts[1:]);counts=collections.Counter()
            if not eligible_event(path):
                stats["excluded_nonselected_event_files"]+=1
                per.append({"path":path,"status":"EVENT_EXCLUDED"})
                continue
            raw=z.read(entry)
            try:
                try: data=raw.decode("utf-8-sig")
                except UnicodeDecodeError:data=raw.decode("latin1")
                records=list(m.parse_pbn(data))
            except ValueError as e:
                stats["parse_error_files"]+=1;per.append({"path":path,"status":"PARSE_ERROR","reason":str(e)});continue
            sha=m.digest(raw)
            for i,rec in enumerate(records,1):
                counts["parsed"]+=1
                try: row=normalize(rec,path,sha,i)
                except (ValueError,KeyError,IndexError) as e:
                    counts["rejected"]+=1;rejects[str(e)]+=1;continue
                family=row["family"]
                if family in known:counts["baseline_duplicates"]+=1;continue
                if family in candidates:
                    counts["candidate_duplicates"]+=1
                    if quality(row)>quality(candidates[family]):candidates[family]=row
                    continue
                candidates[family]=row;counts["unique_candidates"]+=1
            stats.update(counts);stats["processed_files"]+=1
            per.append({"path":path,"status":"PROCESSED","sha256":sha,**counts})
    ordered=sorted(candidates.values(),key=lambda r:(tuple(-int(x) for x in quality(r)),r["family"]))
    selected=ordered[:max(0,target-len(base))]
    combined=base+selected
    if len({r["id"] for r in combined})!=len(combined) or len({r["family"] for r in combined})!=len(combined):raise ValueError("duplicate combined corpus")
    if not all(not r["training_eligible"] and not r["publish_eligible"] for r in combined):raise ValueError("rights flags changed")
    new="".join(json.dumps(row,ensure_ascii=False,sort_keys=True)+"\n" for row in selected).encode()
    report={"schema_version":1,"source":elite.REPO,"archive_url":ARCHIVE_URL,"archive_sha256":ARCHIVE_SHA,
       "rights":elite.RIGHTS,"baseline_count":len(base),"baseline_sha256":m.digest(base_raw),
       "target":target,"target_met":len(combined)>=target,"cumulative_count":len(combined),"new_count":len(selected),
       "unique_candidates_available":len(candidates),"unique_rotation_families":len(combined),
       "new_annotated_candidates":sum(r["expert_commentary_candidate"] for r in selected),
       "new_full_13_tricks":sum(r["full_replay"] for r in selected),"new_partial_replays":sum(not r["full_replay"] for r in selected),
       "new_slams":sum(r["declared_target"]>=12 for r in selected),
       "new_by_event":dict(collections.Counter(r["source_event"] for r in selected)),
       "new_by_role":dict(collections.Counter(r["material_role"] for r in selected)),
       "cumulative_by_role":dict(collections.Counter(r["material_role"] for r in combined)),
       "stats":dict(stats),"reject_reasons":dict(rejects),"archive_pbn_count":len(entries),
       "solver_verified":0,"training_eligible":0,"publish_eligible":0,
       "new_sha256":m.digest(new),"combined_sha256":m.digest(base_raw+new),
       "limits":"Historical games and recorded prefixes are not verified teaching puzzles. Commentary detection is heuristic. No Core, DDS, single dummy, difficulty calibration, or training rights clearance.",
       "files":per}
    m.atomic(out/"elite_batch5.jsonl",new)
    m.atomic(out/"corpus_5000.jsonl",base_raw+new)
    m.atomic(out/"batch5_report.json",(json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(json.dumps({k:v for k,v in report.items() if k!="files"},ensure_ascii=False))
    return 0 if report["target_met"] else 2

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--target",type=int,default=5000)
    a=ap.parse_args()
    if not 1<=a.target<=10000:ap.error("target outside bounded research scope")
    sys.exit(run(a.out,a.target))
