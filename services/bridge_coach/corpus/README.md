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


## 2026-12-01 BC-IMPORT-0005 — 5,000 unique local research records

基底 1,008，新增 3,992；總數 5,000。固定來源 ContractBridge/pbn-files revision baa1b3df9b54d071c155670a85cbb45727c5916c，官方 repository ZIP SHA256 7011b26be4c3c8f1744d4a5b9431471a37fbdf29e410578c70bcba1806e12e95。1,394 PBN，排除不明比較/單張/未選年代 63 檔，4 檔解析問題，1,327 檔成功解析、44,470 記錄，25,062 拒絕、884 基底重複、10,021 候選重複；8,503 唯一候選選 3,992。新增 73 具主打相關註解候選（heuristic）、474 完整 13 磴、3,518 部分合法重播、346 滿貫，57 賽事資料夾。不能稱 5,000 道已證明國手級主打題。23/23 Python 3.15.2 unit tests PASS；離線重跑兩次同 SHA256 8f80ea5cf238138974b22462ded1eee9219126d6c695455e76273b174bdbd73f。本機 ~/Downloads/BridgeCoach-Corpus/corpus_5000.jsonl（12,605,415 bytes）、batch5_report.json。原始及整理資料留本機，公開 repo 只保存程式/測試/統計。研究用途；訓練、發布權利尚未清權；Core、DDS、single dummy、難度校準、CI NOT RUN。Bridge Training CC0 但禁止未授權批量擷取，未爬取。原 QA HOLD/NO-GO 不變。下一步優先驗證有教學解說的材料、取得授權資料及訓練權利，不再以競技牌譜數量冒充教練品質。

Reproduction: download the pinned archive using the URL and digest in batch5_summary.json into the private corpus folder under the exact name competition_archive_baa1b3d.zip, then run `python3 import_batch5.py --out "$HOME/Downloads/BridgeCoach-Corpus" --target 5000` with the previous corpus_1000.jsonl in place. Run `python3 -m unittest discover -p 'test_*.py'`. No dataset committed. Full per-file report remains local.


## BC-CURATE-0001 — Organize all 5,000 existing records

No new downloads. Preserve corpus_5000.jsonl unchanged. From corpus scripts, run:

```sh
python3 -m unittest discover -p 'test_*.py'
python3 curate_corpus.py --out "$HOME/Downloads/BridgeCoach-Corpus"
```

Output private organized_v1/: corpus_5000_curated.jsonl (schema v2, original row hash/line, source hash audit, normalized vulnerability, curation status, technique candidates, unchanged rights), catalog.sqlite3 (5,000 searchable records, 1,022 candidate tag associations and byte offsets), review_queue.csv, curation_report.json. See [curation_summary.json](curation_summary.json) for public aggregate only. All 5,000 unique deals rechecked, 1,024 distinct source URLs checked against exact cached bytes, 5,000 matching hashes, 486 complete recorded replays and 3,901 recorded prefixes rechecked, 613 no recorded replay, 12 legacy prefix labels clarified in curation.replay_status (original status retained). Q1 457 annotated with contract/declarer/lead; Q2 232 annotated incomplete; Q3 483 nonannotated full replays; Q4 3,828 other research; Q0 0 structural/source/replay quarantine. 527 records have candidate tags; source topics versus commentary mentions are separately labeled and unverified. Source difficulty preserved, coach level null. 30/30 Python 3.15.2 tests PASS, deterministic JSONL/CSV/report rebuild PASS, all 5,000 SQLite offsets checked; no Core/DDS/single dummy/CI/training executed. Raw data and all private outputs remain local; do not publish, train, or bundle into Flutter. No automatic train/test assignment.


## C04 — Source evidence segmentation and candidate extraction (first pass)

Run `python3 extract_lesson_evidence.py --out "$HOME/Downloads/BridgeCoach-Corpus"` against the pinned organized_v1 baseline. All 689 annotated records segmented with exact character offsets and SHA256; 11,299 spans (6,747 narrative, 4,549 script directives, 3 card diagrams), all non-whitespace covered. 224 records contain parsed script card mentions; source script commands are not legal plays or a verified policy. Candidate sections: objectives, strategy, conditions, defense, warnings, alternatives, bidding, outcome and teaching prompts. Historical/mixed reports (237) are explicitly not optimal labels. Source contract and lead mentions remain candidates, do not repair missing metadata automatically. Private outputs knowledge_c04_v1/lesson_evidence_689.jsonl, semantic_review_queue.csv, c04_report.json; public aggregate [c04_summary.json](c04_summary.json). 37/37 tests PASS, deterministic JSONL/CSV/report rebuild PASS. No original or curated data changes; no source text uploaded. This is C04 first-pass evidence preparation, NOT expert semantic refinement of 689 solutions. 0 expert-reviewed/solver verified/eligible; contextual ambiguities, actual strategy extraction, C05 metadata repair, DDS, single-dummy and difficulty calibration remain open. Rule-based candidate routing can match negated, historical or defensive mentions. No LLM used.


## C04-B B01 — ChatGPT-assisted source review

Owner selected ChatGPT-driven case-by-case research rather than a local semantic model. 20 Q1 Baker lessons across seven source topics, 80 structured interpretations and 20 separate design hypotheses, 243 evidence links. Six source-advanced, 12 intermediate, two beginner; no coach-level calibration. One source inconsistency flagged (requires independent verification), three conditional probability cases; all strategy claims remain unverified. Prior three local-model trial proposals excluded. No corpus/model training rights promotion or public redistribution. Only code and aggregate [c04b_b01_summary.json](c04b_b01_summary.json) in repo. Private notes and derived reviews at knowledge_c04b_chatgpt/ under local corpus root; the B01-specific binder requires the private notes, not distributed with repo. Run `python3 bind_semantic_reviews.py --out "$HOME/Downloads/BridgeCoach-Corpus"`. 44/44 unit tests PASS, deterministic binding PASS; binding verifies references, not semantic entailment or optimal play. Remaining 669 annotated records (437 Q1, 232 Q2). No DDS, single-dummy, expert certification or CI run. No training/publishing eligibility. Future batches need incremental review ingestion and independent verification, not automatic promotion.


## C04-B B02 — 100 cumulative ChatGPT-assisted source reviews

B02 adds 80 individually reviewed Q1 Baker lessons in four 20-case parts, preserving B01 unchanged. Cumulative 100 unique IDs/families, 400 interpretations, 1,305 verified evidence reference links (reference integrity only), 100 separate design hypotheses. Full source-topic coverage: elimination 25/25, entries 20/20, squeeze 20/20, hold-up 15/15; trump management 15/20, finessing 2/20, suit establishment 3/20. Source labels: advanced 45, intermediate 53, beginner 2; no coach difficulty calibration. [Aggregate report](c04b_b02_summary.json). Run `python3 merge_semantic_reviews.py --out "$HOME/Downloads/BridgeCoach-Corpus"` with local private B01 and B02 notes (not in repo). Incremental merge rebinds B01 and verifies its pinned output hash, validates each new note against source evidence, rejects duplicate IDs/families and non-dedicated lessons, and writes cumulative JSONL/index/report. 49/49 unit tests PASS, deterministic rebuild PASS. All four private part files retained. No local LLM, no model training, no expert certification, DDS, single-dummy verification, independent counterexample proof, or CI run. 589 annotated cases remain (357 Q1, 232 Q2). B03 requires extending the incremental binder beyond the B02 cap of 100 and actual source reviews. Source material and case-level analyses remain private; no rights promotion.


## C04-B B03 — 200 cumulative source reviews

B03 adds 100 individually reviewed Q1 Baker cases (remaining 40 dedicated lessons and 60 mixed practice cases), completing all 140 dedicated lessons. 200 unique IDs/families, 800 interpretations, 2,253 evidence links, 200 generation hypotheses. Source difficulty labels: 45 advanced, 75 intermediate, 20 beginner, 60 mixed; no coach-level calibration. [Aggregate report](c04b_b03_summary.json). Run `python3 merge_b03_reviews.py --out "$HOME/Downloads/BridgeCoach-Corpus"` with local private B01/B02/B03 notes. Rebinds and verifies pinned B01/B02 artifacts, rejects duplicates and out-of-scope roles, admits general practice cases, writes cumulative JSONL/index/report. 54/54 tests and deterministic rebuild PASS. B03 adds two source-review flags: inconsistent honor notation and apparently pre-rotation seat text, both pending investigation. All analyses remain private research interpretations; no DDS, single-dummy, independent counterexample, expert certification, CI, training, or publication rights verification. Remaining 489 annotated cases (257 Q1, 232 Q2). B04 needs extending the cumulative cap and explicitly supporting annotated competition sources without treating historical play as optimal.


## C04-B B04 — checkpoint, 261/457 (in progress)

B04 adds 61 individually reviewed Q1 cases: 40 Baker mixed practice cases (completing the 100 Deals series), 13 RealBridge teaching cases, and 8 annotated elite competition cases. Cumulative 261 unique IDs/families, 1,044 interpretations, 2,771 evidence links, 261 original design hypotheses. Four additional competition cases have insufficient declarer-play evidence and are triaged, not counted as reviewed. [Aggregate report](c04b_b04_summary.json). Run `python3 merge_b04_reviews.py --out "$HOME/Downloads/BridgeCoach-Corpus"` with private B01–B04 notes and triage. Rebinds pinned B01–B03, validates source evidence and role/rights gates, separates historical commentary from optimality, rejects overlapping reviewed/triage IDs. 61/61 tests PASS, deterministic rebuild PASS. Remaining Q1 196 (109 practice, 68 elite, 19 competition reference, including 4 triaged); Q2 232. Do not inflate review count by treating bidding-only commentary as declarer solutions. B04 remains incomplete. No DDS, single-dummy, expert certification, CI, model training, or publication approval. Private source/case-level analysis not in GitHub.


### B04 checkpoint — 300/457 (in progress)

Added 39 individually reviewed Baker 100NT cases (001–040 excluding 014, which is absent from the pinned curated corpus). Cumulative 300 unique IDs/families, 1,200 interpretations, 3,186 evidence links, 300 design hypotheses. The first 261 records reproduce the previous checkpoint SHA-256 exactly; all original corpus and B01–B03 hashes remain unchanged. Existing B04 merger and 61/61 tests pass; deterministic rebuild PASS. Remaining Q1 157 (60 Baker 100NT, 10 other mixed practice, 68 elite, 19 competition reference, including the previous 4 evidence triage); Q2 232. Eleven cumulative source inconsistency flags require follow-up. No DDS/SD/expert certification/difficulty calibration/CI/model training/publication approval. Private notes and source material remain local.


### B04 checkpoint — 360/457 (in progress)

Added 60 individually reviewed Baker 100NT cases 041–100, completing all 99 cases in the pinned curated corpus (014 absent). Cumulative 360 unique IDs/families, 1,440 interpretations, 3,907 evidence links, 360 original design hypotheses. The first 300 records reproduce the previous checkpoint hash exactly; original corpus and B01–B03 unchanged. Existing merger, 61/61 tests, deterministic rebuild PASS. Added topics include trump coup, trump elopement, jettison, automatic squeeze, dual-entry hold-up timing, and objective-dependent crossruff sequencing. Sixteen cumulative source-inconsistency flags are hypotheses pending reconciliation, not certified corrections. Remaining Q1 97 (10 mixed practice, 68 elite, 19 competition reference, including 4 prior evidence triage); Q2 232. No DDS/SD/expert certification/difficulty calibration/CI/model training/publication approval. Private notes and source material remain local.


### B04 checkpoint — Q1 disposition 457/457; 421 reviewed, 36 pending evidence

Added 61 individual source reviews (10 remaining general practice, 42 elite competition, 9 competition reference) and 32 evidence-triage cases. All 457 Q1 IDs now have a disposition: 421 reviewed and 36 triaged, with no overlap or omission. The semantic-review target of 457 is NOT complete. Cumulative 1,684 interpretations, 4,195 evidence links, 421 design hypotheses, 22 source-inconsistency flags. All 362 teaching/practice cases reviewed; competition 59 reviewed / 95, with 36 pending evidence (26 elite, 10 reference). Prior 360 records and original corpus hashes unchanged, 61/61 tests and deterministic rebuild PASS. A local metadata check found nonempty recorded_tricks for the 26 triaged archive cases, including one full_replay=true flag, and nonempty play_evidence for the 10 triaged RealBridge cases. These are candidates for a follow-up evidence audit, NOT certified play sequences or proof of strategy. Q2 remains 232. No DDS/SD/expert certification/difficulty calibration/CI/model training/publication approval. Private source material, individual reviews and triage notes remain local.


### B04 Evidence Recovery — 36/36 audited, independent historical supplement

The 36 previously triaged Q1 cases were re-read from pinned local PBN sources, matching source hashes, deal/family, board, commentary, auction, contract and declarer. Recovered previously omitted play sequences for all 10 RealBridge cases. Four complete 13-trick replays match reported results; 32 legal prefixes have compatible result bounds. Total 234 complete tricks, 16 partial-trick cards, 478 declarer-side actions. 36 individually authored historical notes bound to 158 recorded-card anchors: 32 decision candidates and 4 limited-evidence cases. Previous triage retained as history; supplement does not change 421 semantic source reviews or claim 457 certified strategies. Run `python3 audit_b04_replay.py --out "$HOME/Downloads/BridgeCoach-Corpus"` then `python3 bind_b04_recovery.py --out "$HOME/Downloads/BridgeCoach-Corpus"` with existing private inputs and archive. [Aggregate report](c04b_b04_recovery_summary.json). 71/71 tests PASS, deterministic rebuild PASS; original 5000 and prior 421 unchanged. This audits the selected 36, not a corpus-wide importer fix. B04 evidence recovery complete, semantic target still 36 short; next prioritize B05 Q2 (232) with original-PBN recovery when needed. Historical play is not optimality proof. No corpus DDS/SD/expert/difficulty/CI/training/publication approval.


### B05 checkpoint — Q2 source audit 232/232, semantic reviews 16/232

All Q2 records matched 13 pinned local RealBridge PBN files by hash, deal/family, board, ordinal, commentary and auction. None has recorded play or a result in the original source. 32 explicit contract/declarer pairs; 184 legal auction-derived contexts (including explicit pairs), 45 without auction calls, 3 unfinished auctions with unsupported '+' placeholder. No invented historical leads or results. Independent B05 overlay separates original fields, derived auction context and source teaching scenario; suggested leads checked against opening leader's hand, never historical. First 16 cases individually reviewed (Set 1 and Set 2 slam series), 64 interpretations and 108 commentary links plus scenario references, two source inconsistency flags. 437 semantic reviews cumulative plus 36 separate B04 historical supplements. 216 Q2 remain. Run `python3 review_b05.py --out "$HOME/Downloads/BridgeCoach-Corpus"` with private sources and notes. 79/79 tests PASS, deterministic rebuild PASS, pinned corpus and B04 unchanged. [Aggregate report](c04b_b05_summary.json). No solver verification, certified difficulty, CI, training or publication rights.


### B05 checkpoint — 37/232 semantic reviews

Completed the 21 remaining-in-Q2 Boot Camp April 2023 cases (all 21 in the pinned scope), adding 84 interpretations and 235 claim evidence links. B05 cumulative 37 unique IDs/families, 148 interpretations, 343 claim links, 37 hypotheses; 30 conditional, 3 probability, 4 source-inconsistency flags. Cumulative 458 semantic reviews plus 36 separate historical supplements = 494 dispositions of 689. Prior 16 reviews, source-context audit, original 5000, and B04 hashes unchanged. 79/79 local tests and deterministic rebuild PASS. Key topics: Bath Coup, deceptive play versus best defense, choosing the danger hand, loser-on-loser unblocking, safety play at extreme distributions, double entries and exact spot cards, reading shapes before a two-way finesse. All 21 contexts are teaching scenarios, not historical recorded play. Next September Boot Camp (24), May 2024 (24), Slam Zone (5); remaining Q2 195. Parallel WP03 bounded suit-combination solver preserved but not run on these records. No independent solver verification, certified difficulty, CI, model training or publication permission.
