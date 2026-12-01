# WP04-H01 — targeted transport and safety-play candidates

Research only, no production or full-board certification. This module leaves
the original generator v1 and its reproducible manifests unchanged. It uses
the newly available WP03-B isolated suit solver and WP03 fixed-world DDS.

## What is tested

ENTRY_MANAGEMENT: dummy has 5–6 cards in the candidate suit with A and
without a partnership K; declarer has 2–3. Exactly one outside dummy suit
with A/K, containing an A not in the opening lead suit. Count immediate
combined outside top runs optimistically (ignoring entries and blockage);
target in the long suit = contract target minus this count, within 2 to
dummy length minus one. Compare zero vs one assumed external dummy entry,
with one permitted suit loss and no external South entry.

SAFETY_PLAY: 4–5 or 5–4 spades missing Q, A/K split between declaring
hands, each holding an outside A. Target four suit tricks; compare zero vs
one permitted suit loss with one assumed external entry per hand.
Neither the outside aces nor the top-run counts prove actual access or
available loss budget on the full board.

Both are untouched-suit, South-to-lead conditional models, not actual
opening-lead decisions. Only the opening-lead card is known in the
defenders' hands; vacancies East=13, West=12. No auction inference or
defender lead likelihood. All remaining suit allocations receive WP03-B's
exchangeable-card combinatorial weights. No ruffs/side-suit play; the
reported success mass is robust within the isolated model, not the
probability of making the contract. DDS uses the actual fixed candidate
separately, and must never feed hidden holdings into the suit model.

A candidate is retained for further research only when DDS says the
fixed world is feasible and both isolated models solve exactly with
a measured value or first-action-set difference. A first-action-set
change is not a claim of a unique correct play or a full-board strategy
change. Unknowns, equal comparisons, and below-target DDS are not promoted.
Publication and full-board certification are hard false.

## Reproduction

From services/bridge_coach, with the existing WP03 native environment
and solver package dependencies configured:

    python3 -m wp04_h01 \
      --baseline /private/benchmark_102.private.json \
      --corpus /private/corpus_5000_curated.jsonl \
      --corpus-sha256 <pinned-hash> \
      --private-out /private/h01.private.json \
      --python /private/wp03-venv/bin/python \
      --count 12 --seed 314159 --attempts 50000 \
      --generation-seconds 90 --solver-seconds 90

    COACH_WP04_DDS_PYTHON=/private/wp03-venv/bin/python \
      python3 -m unittest discover -s tests -p 'test_*.py' -v

Private outputs only, outside repository, mode 0600. DDS and isolated
solver each have a separate per-group budget. Solver limits per model:
64 worlds, 500000 nodes, 256 frontier, 5000000 stored decisions, 5 seconds.
No retry without limits. In the first exploratory run 6/16 models
returned UNKNOWN with the smaller limits; after raising bounded limits
all 16 solved exactly. This does not remove exponential search limits.

## Actual H01 checkpoint (2026-12-01)

Pinned upstream master b8e901cc9b10603e9bcc56eb24129dab34315851,
WP04 prior branch 1b2e260; merge resolved two append-only doc conflicts
by preserving both authors' complete records. No edits to WP03 or corpus.
Mac arm64, prior Python 3.15.2 / Dart 3.14.0 / native DDS 2.9.0.

Previous pool: 68 entry/safety candidates, 8 match new conditions (4 each),
7 retained after DDS. New targeted generation: 32030 attempts examined,
24 candidates (12 per technique), unique family/coarse fingerprints
against 5000 corpus rows and all 102 previous candidates. 18 DDS-feasible,
6 below target, 0 DDS unknown. All 48 new isolated model evaluations
exact within model: 18 improved value, 14 of those also changed best
first-action set, 6 no measured difference. 14 retained after combined
gates; 12 of them changed the best first-action set. Entry retained 3/12,
safety 11/12. Including baseline: 32 pairs / 64 exact models / 21 retained.
Safety conditional model guarantees 10/12 with allowed loss; entry 0/12.
Not a head-to-head proof of increased full-board quality or difficulty.
24 full PBN reconstructed from Core seeds; private output SHA256 in
aggregate report, full second-run benchmark not executed. 29/29 WP04
tests including six H01 tests; targeted Dart analyze PASS.
No full-board SD, per-puzzle alternate policy/wrong-route witness, expert
review, difficulty, CI, training, release or device QA. Formal WP04 0/9
and QA HOLD/Production NO-GO unchanged. Next H02: elimination/endplay
templates with explicit exit and entry constraints, not mere label matching.
