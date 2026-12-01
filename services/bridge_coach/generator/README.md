# BC-WP04 — offline original puzzle candidate generator (scoped checkpoint)

This is a private research tool, not a published coach, general live analysis
endpoint, or a second rules engine. The implementation uses only independently
seeded Bridge Core deals, never copies source lessons or trains on the corpus.

## Reproduce

From services/bridge_coach (Python 3.15.2 and Dart 3.14.0 were tested):

    python3 -m unittest discover -s tests -p 'test_*.py' -v
    python3 -m generator generate --technique ENTRY_MANAGEMENT --count 3 --seed 42 --attempts 20000 --budget-seconds 90
    python3 -m generator benchmark --count 34 --seed 42 --attempts 20000 --budget-seconds 90 --exclude-corpus /private/corpus_5000_curated.jsonl --corpus-sha256 <pinned-sha256> --private-out /private/benchmark_102.json
    python3 -m generator verify --private-file /private/benchmark_102.json --puzzle <private-id>

The private output must be outside the checkout and absent before writing; mode
0600, atomic no-overwrite publication. Do not commit full PBN, private IDs,
deterministic seeds linked to individual playable puzzles, or analysis records.
CLI stdout is aggregate only. Reproduction requires the same Core/SDK and
generator fingerprints; a budget stop can reduce output. The generation time
budget is per template and excludes corpus indexing/fingerprinting.

For native WP03 screening use the existing isolated endplay 0.5.12 / DDS 2.9.0
environment documented in ../solver/README.md. Do not install a new unpinned
native binary or expose this tool to live games.

    (cd solver && dart pub get)
    COACH_WP04_DDS_PYTHON=/private/wp03-venv/bin/python python3 -m unittest discover -s tests -p 'test_*.py' -v
    python3 -m wp04_integration --private-file /private/benchmark_102.json --private-out /private/screen_entry.json --technique ENTRY_MANAGEMENT --python /private/wp03-venv/bin/python --budget-seconds 75 --sd-count 3

Repeat the last command for SAFETY_PLAY and COMBINING_CHANCES with different
private output paths. The native integration tests are skipped unless explicitly
configured; skips do not count as real DDS tests.

## Implementation boundaries

| Slice | Actual scope | Remaining acceptance |
| --- | --- | --- |
| A | Seed/budget/provenance, private candidate models, CLI, Core oracle | Full formal PublicPuzzle/PrivatePuzzle schema and release registry |
| B | Three versioned structural hypotheses: entry, safety, combining chances | Proof of technique necessity and expansion |
| C | Rejection search over existing Core seeded deal sampler, legal lead | More expressive constraints/conditional dealer; endplay high-level unavailable |
| D | Same-suit two-card exchange, legal Core replay, lineage, near-fingerprint | Meaningful strategy contrast proof |
| E | Fail-closed stage statuses, full 52-card witness replay, actual DDS screen | Common policy, wrong-route witness for each candidate, independent alternative-solution verification |
| F | Exact canonical family plus coarse length/honor-shape screening, 5000-case read-only corpus index | Broader similarity and rights review; not a semantic originality certificate |
| G | Actual WP03 DDS after specified lead, public-only bounded belief and proof request | Full-game single-dummy policy, difficulty and release gate; CI |

Core validates the full 52-card deal, ownership, opening lead and replay.
The generator does not implement a second play engine. Structural template
matches are hypotheses, not a correct solution or guarantee of makeability.
Synthetic training contract and opening lead are explicitly specified;
no auction is fabricated.

Canonical family ignores rotation, suit names and contract context.
Exact puzzle identity preserves declarer-relative context, strain, level
and lead. Coarse screening preserves suit lengths and AKQJT, with the
same symmetries; it can over/under-detect semantic similarity.
The existing 5000 curated rows are read only for private fingerprints.

DDS and Single Dummy request types are separate. SD receives known declarer
and dummy hands, public lead and contract only; no full PBN, private seed
or hidden-world identifier. WP03's public belief enumeration begins with
a legal world constructed from those observations; its eight-world
deterministic prefix is not a representative sample or probability.
WP03 full-game verification currently returns UNKNOWN (four-trick limit).
An unverified port response, including a mock claiming a proof, cannot
promote publication status. Fixed-world DDS below target rejects that
candidate; feasible DDS does not prove a strategy under hidden information.
A complete Core-replayed outcome witnesses only that particular legal line,
not an optimal or common policy.

## Actual benchmark (2026-12-01)

See ../wp04_integration/benchmark_summary.json for aggregate evidence.
102 structural candidates (34 per template) were generated, all unique by
family and coarse fingerprint within the batch, screened against the
5000 pinned corpus fingerprints, reproduced byte-for-byte, and then
solved using actual DDS 2.9.0. 79 fixed-world feasible, 23 below target,
zero DDS unknown in the successful batch. Nine bounded SD checks used
eight worlds each, incomplete coverage, all UNKNOWN. Nine same-suit
small-card contrastive pairs had 18 native DDS evaluations but no
difference in maximum fixed-world tricks or makeability; no claim that
strategy differs. 23/23 generator/native tests and 58/58 Bridge Core
tests passed; targeted Dart analyze passed. One failed initial DDS batch
(34 UNKNOWN) was diagnosed as a broken pipe after async stdin read to EOF;
a private line protocol resolved it without altering WP03.

Formal WP04 acceptance requires at least three verified original complete
puzzles for each of the three templates. **0/9 certified, 0 publishable.**
The 102 candidates are not the later 100-puzzle release goal. No difficulty
calibration, CI/device QA, expert review, model training, production release,
or formal source-rights approval. All complete hands and screening results
remain outside Git. Only aggregate statistics and synthetic test code are
committed. The WP03 native dependency is reused from its pinned checkpoint;
the generator is on an isolated branch to avoid interfering with B04–B06.
