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
