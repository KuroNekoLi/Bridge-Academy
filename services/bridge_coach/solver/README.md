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

## WP03-C — conditional full-board beliefs (offline research)

ConditionalBeliefProvider.build accepts an authorized teaching position after
dummy exposure. It uses only the declaring-side initial hands, publicly
played-card ownership and observed failure to follow suit. No hidden defender
holding from the source fixture is consulted. A suit-grouped integer DP
counts feasible original assignments under explicit hard HCP/length ranges
on either defender; uniform rank unranking gives iid draws with replacement.
All returned unique worlds must replay via Bridge Core. Default exact support
limit 64; otherwise sampled (default 64 draws, max 4096). Support count is
exact conditional on these hard constraints, not an estimate. Distinct
coverage is unique allocations / support size, NOT posterior mass coverage.
Repeated draws retain multiplicity. Seed reproducibility is scoped to the
tested Dart SDK; private assumption/sample digests bind the inputs and output.

BeliefRange requires explicit evidence text; only genuinely trusted hard
ranges should exclude worlds. BeliefHint multiplies positive integer
likelihood factors (1..100, up to 8 hints) according to initial HCP/shape
ranges; these are caller assumptions, NOT learned auction, lead or carding
likelihoods. Small support: exact normalized conditional weights. Larger
support: self-normalized importance estimates, multiplicities and ESS
(sum weights)^2 / sum squared per-draw weights. ESS is null for exact
enumeration. No model calibration or confidence interval implied.
Impossible conditions, time/node limits and Core replay mismatch yield
UNKNOWN with no worlds; no silent fallback to unconstrained samples.
Full support not required for samples, and sample coverage does not
prove a strategy globally. asWorldSet retains existing 64-world cap.

WeightedPimcEstimate runs genuine DDS on each distinct weighted world
(up to 64), aggregates candidate target fractions, fails closed on any
engine failure or aggregate time-budget check. Time check is cooperative
between subprocess calls, each worker retains its own timeout. A sampled
PIMC fraction is not a population confidence upper bound or a single-dummy
success probability. No behavior-based restricted-choice model yet.

Actual 50/50 suite tests on Mac arm64 Dart 3.14.0 with original DDS 2.9.0
research worker (17 real DDS, 33 non-DDS); 12 new tests. Opening 3NT
fixture: 5,200,300 compatible allocations, 64 distinct iid draws with seed 7,
18,876 counted nodes; hard ranges W HCP 8..12, W diamonds 5, E HCP 6..12,
E spades 2..4: 524,290 allocations, 64 distinct draws, 10,672 nodes.
Independent shape count 70*24310 = 1,701,700; exact 20-world late support
matches prior Core enumeration, source-hidden assignment invariance, four
rotations, explicit void, 4096 draws vs exact weighted posterior, zero support,
resource limits. Genuine DDS weighted 8-draw 3NT fixture: D2/D4 both
0.8333333333333333 under illustrative hint and seed 56, not a calibrated
contract probability. Exact weighted late-world DDS aggregation also checked.
Next: WP03-D/E scalable shared-policy search, model calibration from
authorized evidence, independent full-board replay/witnesses, benchmark,
pinned DDS3 backend, CI and integration. No corpus validation, training,
production or device QA.

## WP03-D — advanced weighted single-dummy research

AdvancedSingleDummySolver.solve evaluates every declarer root card on a
private WorldSet (up to 64 distinct worlds). Inspired by achievable sets
and alpha-mu (https://arxiv.org/abs/1911.07960 and
https://arxiv.org/abs/2101.12639); original implementation, not a full
reproduction of the published alpha-mu heuristic and pruning optimizations.
Core owns all play. Defenders are omniscient adversaries; declarer sees
only common public history. Pareto fronts of achievable success masks:
declarer unions alternatives, defense intersects successful allocations
for every observable legal card, preserving unaffected worlds. Positive
BigInt weights support exact mass comparisons and ties.

No four-trick horizon cap: maxPlies 1..52 (including root), stop early when
target is attained or mathematically impossible. At the search horizon
unresolved worlds have pessimistic zero and optimistic all-active bounds;
only lower-front policies are executable certificates (stop at target,
may be partial on losing worlds). EXACT_WITHIN_SCOPE means per-card
integer lower/upper masses match; BOUNDED_WITHIN_SCOPE means a gap remains.
optimalCards returns positive certified optimal actions, not speculative
ties. Node/time/frontier/memo limits return UNKNOWN and no actions.
Local transposition cache keys include active world indices, remaining hands,
partial trick, turn, score, depth; only per-invocation target and weights.
Private objective hash binds world/weight identity and search configuration.

solveBelief consumes exact BigInt likelihood factors and multiplicities
from WP03-C (the private sample digest format now records likelihood as
an integer string; probabilities/ESS still floating point). Existing
WorldSet 64 cap applies, caller retains exact/sampled belief provenance.
An exact result over a sample is NOT a global probability or guarantee.
Unknown belief or >64 unique worlds is rejected by asWorldSet.

solveWithDdsBounds optionally tightens each root upper mass using genuine
DDS 2.9.0; DDS never supplies an executable lower policy. This is root
bounding, not the full alpha-mu leaf evaluator. Fail closed on DDS failure,
changed binary, certificate conflict or cooperative aggregate time limit.
Hash binds private root DDS scores and binary; worker timeout still applies.

Actual 61/61 solver tests (19 real DDS, 42 non-DDS) on Mac arm64, Dart 3.14.0,
Python 3.13.5/endplay 0.5.12/DDS 2.9.0. 11 new tests: four-world subset oracle
over 15 nonempty subsets and three targets; independent fixed-world
adversarial replay of every positive root certificate on 20 worlds;
monotone depth bounds, positive ties, exact masses, scope digest, budget
limits and real DDS integration. Existing 1H fusion pair: weights 1:3,
CK robust mass 3/4 despite DDS upper 1; 386 nodes, 55 cache hits. 20-world
fixture: C5/C9/CK each 14/20, 1710 nodes, 239 cache hits. Synthetic suit-
per-seat 3C after eight won tricks: five remain, exact target 9 with
4-ply horizon, all five legal leads independently replayed. Opening 3NT
with eight sampled worlds and synthetic hint, horizon one: both D2/D4
bounds 0..5/6 after genuine DDS tightening; no executable winning policy.
No full 3NT common-policy proof, full published alpha-mu, benchmark or
holdout evaluation, production replay/witness service, calibrated models,
CI/device QA/release gate. Next WP03-E scalability and full-deal proof,
WP03-F independent reusable policy replay and counterexample evidence.
