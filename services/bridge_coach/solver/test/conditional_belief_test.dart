import 'dart:io';
import 'package:bridge_core/bridge_core.dart';
import 'package:bridge_coach_solver/bridge_coach_solver.dart';
import 'package:test/test.dart';
import 'finite_world_test.dart' as f;

const leadCard = Card(Suit.diamonds, Rank.ten);
TeachingPosition opening() => TeachingPosition.fromFixture(
  deal: f.deal,
  contract: const Contract(
    level: 3,
    strain: Strain.notrump,
    declarer: Seat.south,
  ),
  history: [leadCard],
);
BeliefRange range(Seat seat, int min, int max, {Suit? suit}) => BeliefRange(
  seat,
  suit: suit,
  min: min,
  max: max,
  evidence: 'synthetic test assumption',
);

void main() {
  test(
    'public defender void forces every unseen card of the led suit to partner',
    () {
      final position = TeachingPosition.fromFixture(
        deal: Deal.suitPerSeat(),
        contract: const Contract(
          level: 3,
          strain: Strain.notrump,
          declarer: Seat.south,
        ),
        history: [
          const Card(Suit.spades, Rank.ace),
          const Card(Suit.clubs, Rank.ace),
          const Card(Suit.diamonds, Rank.ace),
        ],
      );
      final b = ConditionalBeliefProvider.build(position);
      expect(b.status, ConditionalBeliefStatus.exact, reason: b.reason);
      expect(b.supportCount, 1);
      expect(
        b.cardProbability(Seat.east, const Card(Suit.spades, Rank.king)),
        0,
      );
      expect(
        b.cardProbability(Seat.west, const Card(Suit.spades, Rank.king)),
        1,
      );
    },
  );
  test(
    'opening counts and revealed ownership hold across all four seat rotations',
    () {
      for (var rotation = 0; rotation < 4; rotation++) {
        Seat rotate(Seat s) => Seat.values[(s.index + rotation) % 4];
        final deal = Deal({
          for (final seat in Seat.values) rotate(seat): f.deal.hands[seat]!,
        });
        final c = Contract(
          level: 3,
          strain: Strain.notrump,
          declarer: rotate(Seat.south),
        );
        final b = ConditionalBeliefProvider.build(
          TeachingPosition.fromFixture(
            deal: deal,
            contract: c,
            history: [leadCard],
          ),
          draws: 8,
        );
        expect(b.status, ConditionalBeliefStatus.sampled, reason: b.reason);
        expect(b.supportCount, 5200300);
        expect(
          b.cardProbability(rotate(Seat.west), leadCard),
          closeTo(1, 1e-12),
        );
        expect(b.cardProbability(rotate(Seat.east), leadCard), 0);
      }
    },
  );

  test('analytical shape count and full-board observation independence', () {
    final r = range(Seat.west, 5, 5, suit: Suit.diamonds);
    final b = ConditionalBeliefProvider.build(
      opening(),
      hardRanges: [r],
      draws: 8,
      seed: 56,
    );
    // West already showed DT; of 8 unseen diamonds exactly 4 go to
    // West, and its remaining 8 slots are chosen from 17 non-diamonds.
    expect(b.supportCount, 70 * 24310);
    expect(b.status, ConditionalBeliefStatus.sampled, reason: b.reason);
    for (final w in b.worlds.take(3)) {
      expect(
        ConditionalBeliefProvider.build(
          w.position,
          hardRanges: [r],
          draws: 8,
          seed: 56,
        ).sampleDigest,
        b.sampleDigest,
      );
    }
  });
  test('large iid sample approximates a small exact weighted posterior', () {
    final prior = ConditionalBeliefProvider.build(f.fixture());
    final min = prior
        .featureDistribution(Seat.west)
        .keys
        .reduce((a, b) => a < b ? a : b);
    final hints = [
      BeliefHint(range(Seat.west, min, min), inside: 3, outside: 1),
    ];
    final exact = ConditionalBeliefProvider.build(f.fixture(), hints: hints);
    final sample = ConditionalBeliefProvider.build(
      f.fixture(),
      hints: hints,
      exactLimit: 0,
      draws: 4096,
      seed: 2026,
    );
    expect(
      sample.status,
      ConditionalBeliefStatus.sampled,
      reason: sample.reason,
    );
    expect(sample.worlds.length, 20);
    expect(sample.drawCount, 4096);
    expect(
      sample.featureDistribution(Seat.west)[min],
      closeTo(exact.featureDistribution(Seat.west)[min]!, 0.04),
    );
    expect(sample.effectiveSampleSize, lessThan(4096));
  });
  test(
    'real full 3NT after opening lead: weighted PIMC on sampled worlds',
    () async {
      final b = ConditionalBeliefProvider.build(
        opening(),
        draws: 8,
        seed: 56,
        hints: [BeliefHint(range(Seat.west, 8, 12), inside: 3, outside: 1)],
      );
      expect(b.status, ConditionalBeliefStatus.sampled);
      final solver = OfflineDdsSolver(
        python: Platform.environment['COACH_PYTHON'] ?? 'python3',
        worker: File('tool/position_worker.py').absolute.path,
      );
      final result = await WeightedPimcEstimate.estimate(
        b,
        solver,
        targetTricks: 9,
      );
      expect(result, isNotNull);
      expect(result!.beliefStatus, ConditionalBeliefStatus.sampled);
      expect(result.makeFractions.keys.toSet(), {'D2', 'D4'});
      expect(
        result.makeFractions.values.every((v) => v >= 0 && v <= 1),
        isTrue,
      );
      print('sampled 3NT 8 worlds: ${result.makeFractions}');
      expect(
        await WeightedPimcEstimate.estimate(
          b,
          solver,
          targetTricks: 9,
          timeBudget: Duration(microseconds: 1),
        ),
        isNull,
      );
    },
    skip: Platform.environment['COACH_DDS_REAL'] != '1',
    timeout: Timeout(Duration(seconds: 45)),
  );

  test('exact count of opening allocations, deterministic uniform sample', () {
    final b = ConditionalBeliefProvider.build(opening(), seed: 7, draws: 64);
    final same = ConditionalBeliefProvider.build(opening(), seed: 7, draws: 64);
    final other = ConditionalBeliefProvider.build(
      opening(),
      seed: 8,
      draws: 64,
    );
    expect(b.status, ConditionalBeliefStatus.sampled, reason: b.reason);
    expect(b.supportCount, 5200300);
    expect(b.drawCount, 64);
    expect(b.sampleDigest, same.sampleDigest);
    expect(b.sampleDigest, isNot(other.sampleDigest));
    expect(b.distinctCoverage, closeTo(b.worlds.length / 5200300, 1e-12));
    expect(b.effectiveSampleSize, closeTo(64, 1e-8));
    expect(
      b.worlds.fold<double>(0, (a, w) => a + w.probability),
      closeTo(1, 1e-12),
    );
    expect(b.cardProbability(Seat.west, leadCard), closeTo(1, 1e-12));
    expect(b.asWorldSet().count, b.worlds.length);
    print(
      'opening: support ${b.supportCount}, distinct ${b.worlds.length}, nodes ${b.nodes}',
    );
  });
  test('exact small support equals existing Core replay enumeration', () {
    final b = ConditionalBeliefProvider.build(f.fixture());
    final prior = BeliefProvider.enumerate(f.fixture());
    expect(b.status, ConditionalBeliefStatus.exact, reason: b.reason);
    expect(b.supportCount, 20);
    expect(b.asWorldSet().sha256Digest, WorldSet(prior.worlds).sha256Digest);
    expect(b.distinctCoverage, 1);
    expect(b.effectiveSampleSize, isNull);
    expect(b.worlds.every((w) => w.multiplicity == 1), isTrue);
    // Every source fixture has a different hidden assignment, but the
    // public observation, constraints and sampled beliefs must be identical.
    for (final world in prior.worlds.take(3)) {
      expect(
        ConditionalBeliefProvider.build(world).sampleDigest,
        b.sampleDigest,
      );
      expect(
        ConditionalBeliefProvider.build(
          world,
          exactLimit: 0,
          seed: 9,
          draws: 23,
        ).sampleDigest,
        ConditionalBeliefProvider.build(
          f.fixture(),
          exactLimit: 0,
          seed: 9,
          draws: 23,
        ).sampleDigest,
      );
    }
  });
  test('hard initial HCP and shape constraints on both defenders', () {
    final b = ConditionalBeliefProvider.build(
      opening(),
      draws: 64,
      hardRanges: [
        range(Seat.west, 8, 12),
        range(Seat.west, 5, 5, suit: Suit.diamonds),
        range(Seat.east, 6, 12),
        range(Seat.east, 2, 4, suit: Suit.spades),
      ],
    );
    expect(b.status, ConditionalBeliefStatus.sampled, reason: b.reason);
    expect(b.supportCount, lessThan(5200300));
    expect(b.supportCount, greaterThan(64));
    expect(b.featureDistribution(Seat.west, suit: Suit.diamonds).keys, [5]);
    expect(
      b.featureDistribution(Seat.west).keys.every((v) => v >= 8 && v <= 12),
      isTrue,
    );
    expect(
      b.featureDistribution(Seat.east).keys.every((v) => v >= 6 && v <= 12),
      isTrue,
    );
    expect(
      b
          .featureDistribution(Seat.east, suit: Suit.spades)
          .keys
          .every((v) => v >= 2 && v <= 4),
      isTrue,
    );
    print(
      'constrained 3NT: support ${b.supportCount}, distinct ${b.worlds.length}, nodes ${b.nodes}',
    );
  });
  test(
    'small support hard constraints and soft hints match exact prior distribution',
    () {
      final prior = ConditionalBeliefProvider.build(f.fixture());
      final dist = prior.featureDistribution(Seat.west);
      final min = dist.keys.reduce((a, b) => a < b ? a : b);
      final mass = dist[min]!;
      expect(mass, lessThan(1));
      final constraint = range(Seat.west, min, min);
      final exact = ConditionalBeliefProvider.build(
        f.fixture(),
        hardRanges: [constraint],
      );
      expect(exact.status, ConditionalBeliefStatus.exact);
      expect(exact.supportCount, (prior.supportCount! * mass).round());
      expect(exact.featureDistribution(Seat.west).keys, [min]);
      final weighted = ConditionalBeliefProvider.build(
        f.fixture(),
        hints: [BeliefHint(constraint, inside: 3, outside: 1)],
      );
      expect(weighted.supportCount, prior.supportCount);
      expect(
        weighted.asWorldSet().sha256Digest,
        prior.asWorldSet().sha256Digest,
      );
      expect(
        weighted.featureDistribution(Seat.west)[min],
        closeTo(3 * mass / (1 + 2 * mass), 1e-12),
      );
      expect(weighted.assumptionDigest, isNot(prior.assumptionDigest));
      expect(weighted.sampleDigest, isNot(prior.sampleDigest));
      final sampled = ConditionalBeliefProvider.build(
        f.fixture(),
        exactLimit: 0,
        draws: 100,
        hints: [BeliefHint(constraint, inside: 3, outside: 1)],
      );
      expect(sampled.status, ConditionalBeliefStatus.sampled);
      expect(sampled.worlds.fold<int>(0, (a, w) => a + w.multiplicity), 100);
      expect(sampled.effectiveSampleSize, lessThan(100));
      final sum = sampled.worlds.fold<double>(
        0,
        (a, w) => a + w.multiplicity * w.likelihood,
      );
      final sq = sampled.worlds.fold<double>(
        0,
        (a, w) => a + w.multiplicity * w.likelihood * w.likelihood,
      );
      expect(sampled.effectiveSampleSize, closeTo(sum * sum / sq, 1e-10));
    },
  );
  test(
    'public voids and ownership match Core after each of several play prefixes',
    () {
      // After 10 tricks there are 6 unknown cards. Vary public history.
      for (final length in [38, 39, 40]) {
        final pos = TeachingPosition.fromFixture(
          deal: f.deal,
          contract: f.contract,
          history: f.history.take(length).toList(),
        );
        // fixture only contains 40 recorded plays; do not invent later history.
        final exact = ConditionalBeliefProvider.build(pos);
        final old = BeliefProvider.enumerate(pos);
        expect(
          exact.status,
          ConditionalBeliefStatus.exact,
          reason: exact.reason,
        );
        expect(old.complete, isTrue);
        expect(
          exact.asWorldSet().sha256Digest,
          WorldSet(old.worlds).sha256Digest,
        );
      }
    },
  );
  test('impossible constraints, time and node limits fail closed', () {
    final b = ConditionalBeliefProvider.build(
      opening(),
      hardRanges: [range(Seat.west, 0, 0, suit: Suit.diamonds)],
    );
    expect(b.status, ConditionalBeliefStatus.unknown);
    expect(b.reason, 'NO_COMPATIBLE_WORLDS');
    expect(b.supportCount, 0);
    for (final r in [
      b,
      ConditionalBeliefProvider.build(opening(), nodeBudget: 1),
      ConditionalBeliefProvider.build(
        opening(),
        timeBudget: Duration(microseconds: 1),
      ),
    ]) {
      expect(r.status, ConditionalBeliefStatus.unknown);
      expect(r.worlds, isEmpty);
      expect(r.cardProbability(Seat.west, leadCard), isNull);
      expect(() => r.asWorldSet(), throwsStateError);
    }
    expect(
      () => ConditionalBeliefProvider.build(
        opening(),
        hardRanges: [range(Seat.south, 10, 15)],
      ),
      throwsArgumentError,
    );
    expect(
      () => BeliefHint(range(Seat.west, 0, 5), inside: 0, outside: 1),
      throwsArgumentError,
    );
    expect(
      () => ConditionalBeliefProvider.build(
        TeachingPosition.fromFixture(
          deal: f.deal,
          contract: f.contract,
          history: [],
        ),
      ),
      throwsArgumentError,
    );
  });
  test(
    'weighted PIMC on exact late worlds equals explicit weighted DDS aggregation',
    () async {
      final b = ConditionalBeliefProvider.build(
        f.fixture(),
        hints: [BeliefHint(range(Seat.west, 0, 8), inside: 3, outside: 1)],
      );
      final solver = OfflineDdsSolver(
        python: Platform.environment['COACH_PYTHON'] ?? 'python3',
        worker: File('tool/position_worker.py').absolute.path,
      );
      final result = await WeightedPimcEstimate.estimate(
        b,
        solver,
        targetTricks: 7,
      );
      expect(result, isNotNull);
      expect(result!.beliefStatus, ConditionalBeliefStatus.exact);
      expect(result.sampleDigest, b.sampleDigest);
      var sum = 0.0;
      for (final w in b.worlds) {
        final dd = await solver.solve(w.position);
        expect(dd.status, SolveStatus.doubleDummy);
        if (dd.declarerTotalTricks['CK']! >= 7) sum += w.probability;
      }
      expect(result.makeFractions['CK'], closeTo(sum, 1e-10));
      expect(
        await WeightedPimcEstimate.estimate(
          b,
          OfflineDdsSolver(
            python: '/nonexistent/coach-python',
            worker: 'unused',
          ),
          targetTricks: 7,
        ),
        isNull,
      );
    },
    skip: Platform.environment['COACH_DDS_REAL'] != '1',
  );
}
