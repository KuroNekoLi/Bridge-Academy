# BridgeCoach corpus — BC-IMPORT-0001

2026-12-01. Public educational research excerpts only. [manifest](manifest.json) records each source, immutable Wikipedia revisions, access date, attribution, licensing, checks and unresolved rights. [declarer_examples.jsonl](declarer_examples.jsonl) contains 12 manually transcribed examples (3 full deals, 4 two-hand problems, 5 endgames). Card strings SHDC, T=10, empty suit empty string, missing seats omitted. No invented auction, lead rank, hidden deal or prior tricks. These are source illustrations, not certified Bridge Master puzzles. Source prose not reproduced; annotations are new concise summaries. Attribution to Wikipedia contributors via individual revision links; this adapted dataset is offered under CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/) to the extent rights permit; separate upstream material may have different rights and downstream training/model/distribution implications still need review. No general repository code license change.

All records are research-only, training_eligible=false and publish_eligible=false until source rights and strategy checks pass. Grand Coup source diagram failed duplicate-card validation and was quarantined, not imported. WIKI-011/012 share a family and must never split across train/test. Endings are not full deals. Never bundle answer-bearing research files into Flutter or expose them during live play. No player private data.

Import: manual web extraction, structural checks in JS (unique cards, 13/26/52 counts, equal ending lengths, exact opening-lead ownership when available). Manifest captures actual results; no solver/CI executed. Next: BC-WP01 rights-gated ingestion with reproducible parser/dedup tests; then BC-WP03 solver verification and BC-WP02 group splits. BBO/Pavlicek remain reference-only.


## BC-IMPORT-0002 — Automated private research importer

Python standard library only. Source-specific allowlists, 52-card structure validation, exclusion of defense-only and bidding-only Baker lessons, rotation-family dedup across sources, provenance and rights flags. Run from this directory:

```sh
python3 -m unittest -v test_importer
python3 import_realbridge.py --out "$HOME/Downloads/BridgeCoach-Corpus" --target 500
python3 import_realbridge.py --out "$HOME/Downloads/BridgeCoach-Corpus" --target 500 --offline
```

Use a private folder **outside this repository**. Never commit downloaded PBNs or normalized commentary. Baker fixed revision; RealBridge teacher PBN allowlist and SHA256 audit. [combined_report.json](combined_report.json) records observed results: 613 distinct research records, including 238 declarer lessons, 214 general practice and 161 annotated competition references; 413 have explicit contract/declarer, 200 do not. These are not solver-certified problems. No AI training or redistribution authorized; all eligibility flags false. Preserve null for absent source tags. Importer heuristic classification is subject to review; no Core replay/DDS/single-dummy executed. Local unit tests 13/13, deterministic offline rebuild verified; CI NOT RUN. First 12 Wikipedia research records separate and not counted toward 613.


## BC-IMPORT-0004 — Elite competition research expansion

After the BC-IMPORT-0002 baseline is available in a private external directory, run:

```sh
python3 -m unittest -v test_importer test_elite
python3 import_elite.py --out "$HOME/Downloads/BridgeCoach-Corpus" --target 1000 --max-files 60
python3 import_elite.py --out "$HOME/Downloads/BridgeCoach-Corpus" --target 1000 --max-files 60 --offline
```

Pinned archive source [competition_index.json](competition_index.json); [elite_report.json](elite_report.json) records 395 new unique game/slam competition examples, 1008 cumulative research records, 31 new slams, 12 complete recorded plays. PBN seat-column replay validates recorded card ownership, follow-suit and winners; no missing tricks inferred, no second game-state authority. Four files rejected by parser (inline comments), 821 rejected board records and 338 duplicate boards. 21/21 local tests and deterministic offline rebuild verified. No Core/DDS/single-dummy analysis or difficulty calibration performed. Historical results are not optimal-play labels. Rights remain local research only; never commit PBNs or answer-bearing JSONL. 1008 is a corpus-size milestone, not a certified high-level puzzle count.
