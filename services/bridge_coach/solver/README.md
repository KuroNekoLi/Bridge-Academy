# BridgeCoach offline position solver — WP03 checkpoint

Private offline teaching research only. Do not link to the normal live game, BEN, Gateway, player projection, or ranking. Existing DDS3 postgame adapter unchanged.

## Run (tested Mac arm64, Dart 3.14.0, Python 3.13.5)

```sh
python3.13 -m venv /tmp/bridge-coach-dds
/tmp/bridge-coach-dds/bin/python -m pip install --only-binary=:all: -r requirements-research.txt
dart pub get
dart analyze
COACH_PYTHON=/tmp/bridge-coach-dds/bin/python COACH_DDS_REAL=1 dart test --reporter expanded
```

Without COACH_DDS_REAL=1 the 15 native-engine tests are skipped. Remaining tests require Python 3; they are not real DDS evidence.

## Boundary and provenance

* TeachingPosition.fromFixture replays an explicit original/authorized teaching fixture via existing Bridge Core. No live GameState constructor. Scope label is not authorization; never accept untrusted client input or expose the worker.
* OfflineDdsSolver uses one bounded private subprocess per position, JSON via stdin. Rejects timeout, wrong candidates, inconsistent scores. Scores are total declarer tricks including previously won tricks. Core owns legality.
* position_worker.py calls documented DDS 2.9.0 legacy C ABI through locally installed endplay 0.5.12. High-level endplay import timed out on Mac; isolated dylib SetMaxThreads(1) works. Expands equal-card masks. No binary vendored. Pinned DDS3 remains unchanged. Actual dylib SHA256 7f9d5e6f82b2d3f9fb442cc0b5bc00d5056414247b734fcc479b0b88deba1ddf.
* endplay MIT: https://pypi.org/project/endplay/0.5.12/ ; DDS C API: https://github.com/dds-bridge/dds/blob/develop/doc/dll-description.md ; upstream DDS 2.9.0 Apache-2.0: https://github.com/dds-bridge/dds/tree/v2.9.0 . Full wheel provenance and notice audit before redistribution.
* BeliefProvider.enumerate uses only known declaring hands after dummy exposure and publicly played-card ownership. Assigns unknown cards and Core replays. Maximum 64 worlds, default 10,000 assignments. Truncation is explicitly incomplete, deterministic, not a random sample or calibrated probability.
* WorldSet validates common observation and unique full worlds; private SHA256 binds scope. Subset is not global coverage.
* PimcUpperBound.estimate: equal-weight DDS target fractions on supplied worlds, perfect-information upper bound, not single-dummy proof or probability. Any failed world returns null.
* FiniteWorldVerifier.verify: maximum four remaining tricks and 64 worlds, node/time limits. Declarer shares one action per public history; defenders are omniscient adversaries; observation branches retain compatible worlds. Only successful proof emits policy; refutation scoped, not a single fixed-world witness. Incomplete search UNKNOWN.

## Actual checkpoint

28/28 tests (15 real DDS, 13 non-DDS); 12 three-trick positions compared every legal candidate against test-only exhaustive Bridge Core search, 2 full synthetic known outcomes, 1 native PIMC strategy-fusion regression. Synthetic 1H: 20 compatible assignments; two selected worlds admit CK as winning first action under DDS, yet no common 7-trick guarantee (376 nodes). A common 6-trick policy has 47 public decision nodes. Bounded test cases, not competitive strength, corpus certification or full 3NT proof.

Pending: pinned DDS3 arbitrary-position backend, weighted beliefs/representative sampling, full-game common-policy verification, independent policy replay and counterexample witnesses, suit combination solver, performance/CI, API/integration and production gates. No corpus or source rights changed; no device QA or release approval.

## WP03-B — bounded isolated suit combination solver (research)

SuitCombinationSolver.solve(SuitProblem(...)) optimizes the mass of compatible
suit allocations where one public-observation policy meets the target against
every legal defense. Returns exact integer weights per first card, all positive
tied best cards, selected partial success-policy certificate, or UNKNOWN with
empty actions/policy on budget exhaustion.

North/South are declaring hands. Specify remaining ranks (unlisted ranks absent),
initial lead, target tricks, maximum losses, optional forbidden E/W winner,
external entry counts and E/W unknown-card vacancies. No ruffs or side-suit play;
voids pass; regaining lead after loss or transferring lead after a win costs one
external entry. Entries are assumed available, not derived from a complete board.
Core remains the full-game rule authority.

For e,w vacancies and m missing ranks, an assignment of k to East has integer
weight C(e+w-m,e-k). Other unknown cards exchangeable, no auction/lead/card-choice
likelihood. Defaults 13/13 are an unconditional allocation prior; specify actual
vacancies for an ending. Robust success mass under isolated model, not actual
contract success probability. Pareto frontiers of success-world masks preserve
a common policy; defense branches intersect success sets only where legal.
No strategy fusion. Policy keys contain public action suffixes ('-' void, N/S
lead selection). Certificate may lack continuation on failure worlds. Only
selected best action returns a policy. Default budgets: 64 worlds, 100000
nodes, 128 frontier, 1000000 stored decisions, 3s. UNKNOWN worldCount counts
only enumerated allocations. No full suit catalogue claim.

38/38 suite tests on Mac arm64 Dart 3.14.0 (15 real DDS, 23 non-DDS).
10 new tests including independent exhaustive subset AND/OR oracle and
fixed-world adversarial policy replay on 18 deterministic synthetic problems.
AQ/32, missing KJ, South leads, target 2, zero losses, no entries: 13/13 slots
5408312/10400600 = 52%; at 2/2 slots perfect info 5/6 vs common policy 4/6;
at 1/1 slots guaranteed. J82/AT6 missing K75, South leads, target 2, zero
losses, one entry each, 13/13 slots: A 2704156/10400600 = 26%, T/6 0%;
target 1 guaranteed. Entry/forbidden-winner, ties, invalid inputs, limits
tested. No corpus validation, calibrated restricted-choice likelihood,
full-board proof, CI, device QA or release approval.

Next: WP03-C representative sampling/weighted full-board beliefs, pinned
DDS3 backend, scalable full-board verification and independent witness replay.
