part of '../bridge_coach_solver.dart';

/// Explicitly supplied feature of a defender's ORIGINAL thirteen-card hand.
/// Null suit means HCP. A hard range is an assumption, not an inferred fact.
final class BeliefRange {
  BeliefRange(
    this.seat, {
    this.suit,
    required this.min,
    required this.max,
    required this.evidence,
  }) {
    if (min < 0 ||
        max < min ||
        max > (suit == null ? 37 : 13) ||
        evidence.trim().isEmpty ||
        evidence.length > 256) {
      throw ArgumentError('Invalid belief range');
    }
  }
  final Seat seat;
  final Suit? suit;
  final int min, max;
  final String evidence;
  bool _matches(int n) => n >= min && n <= max;
  Map<String, Object?> _json() => {
    'seat': seat.letter,
    'suit': suit?.pbn,
    'min': min,
    'max': max,
    'evidence': evidence,
  };
}

/// Positive likelihood ratio supplied by a researcher, NOT a calibrated
/// auction/lead/carding model. Cannot silently eliminate a legal world.
final class BeliefHint {
  BeliefHint(this.range, {required this.inside, required this.outside}) {
    if (inside < 1 || inside > 100 || outside < 1 || outside > 100) {
      throw ArgumentError('Likelihood factors must be positive integers <=100');
    }
  }
  final BeliefRange range;
  final int inside, outside;
  Map<String, Object?> _json() => {
    'range': range._json(),
    'inside': inside,
    'outside': outside,
  };
}

enum ConditionalBeliefStatus { exact, sampled, unknown }

final class WeightedWorld {
  const WeightedWorld._(
    this.position,
    this.multiplicity,
    this.exactLikelihood,
    this.probability,
  );
  final TeachingPosition position;
  final int multiplicity;
  final BigInt exactLikelihood;
  double get likelihood => exactLikelihood.toDouble();
  final double probability;
}

/// Research-only result. Coverage is fraction of distinct feasible allocations
/// visited, not posterior probability mass. ESS is importance ESS over draws.
final class ConditionalBelief {
  ConditionalBelief._(
    this.status,
    this.reason,
    this.supportCount,
    this.drawCount,
    this.nodes,
    this.seed,
    this.assumptionDigest,
    List<WeightedWorld> worlds,
    this.effectiveSampleSize,
  ) : worlds = List.unmodifiable(worlds);
  final ConditionalBeliefStatus status;
  final String? reason;
  final int? supportCount;
  final int drawCount, nodes, seed;
  final String assumptionDigest;
  final List<WeightedWorld> worlds;
  final double? effectiveSampleSize;
  double? get distinctCoverage => supportCount == null || supportCount == 0
      ? null
      : worlds.length / supportCount!;
  bool get hasCompleteSupport => status == ConditionalBeliefStatus.exact;

  /// Private reproducibility identity includes draws and weights.
  String get sampleDigest => sha256
      .convert(
        utf8.encode(
          jsonEncode({
            'assumptions': assumptionDigest,
            'status': status.name,
            'seed': seed,
            'worlds': [
              for (final w in worlds)
                {
                  'deal': w.position._state.deal.toPbn(),
                  'count': w.multiplicity,
                  'likelihood': w.exactLikelihood.toString(),
                  'probability': w.probability,
                },
            ],
          }),
        ),
      )
      .toString();
  double? cardProbability(Seat seat, Card card) {
    if (status == ConditionalBeliefStatus.unknown) return null;
    return worlds
        .where((w) => w.position._state.deal.hands[seat]!.contains(card))
        .fold<double>(0, (a, w) => a + w.probability);
  }

  /// Weighted distribution of original holding features (offline hypotheses).
  Map<int, double> featureDistribution(Seat seat, {Suit? suit}) {
    final result = <int, double>{};
    for (final w in worlds) {
      final n = _feature(w.position._state.deal.hands[seat]!, suit);
      result[n] = (result[n] ?? 0) + w.probability;
    }
    return Map.unmodifiable(result);
  }

  WorldSet asWorldSet() {
    if (status == ConditionalBeliefStatus.unknown)
      throw StateError('No belief');
    return WorldSet(worlds.map((w) => w.position).toList());
  }
}

int _hcp(Card c) =>
    c.rank.index >= Rank.jack.index ? c.rank.index - Rank.ten.index : 0;
int _handHcp(Iterable<Card> cards) => cards.fold<int>(0, (a, c) => a + _hcp(c));
int _feature(Iterable<Card> cards, Suit? suit) =>
    suit == null ? _handHcp(cards) : cards.where((c) => c.suit == suit).length;

final class _BeliefChoice {
  const _BeliefChoice(this.mask, this.count, this.hcp);
  final int mask, count, hcp;
}

final class _BeliefLimit implements Exception {
  const _BeliefLimit(this.reason);
  final String reason;
}

/// Count feasible allocations exactly using suit-grouped dynamic programming,
/// then unrank uniformly with replacement, or enumerate all small supports.
/// Only declaring-side cards and PUBLIC play ownership/voids are inputs.
final class ConditionalBeliefProvider {
  static ConditionalBelief build(
    TeachingPosition observation, {
    List<BeliefRange> hardRanges = const [],
    List<BeliefHint> hints = const [],
    int seed = 42,
    int draws = 64,
    int exactLimit = 64,
    int nodeBudget = 1000000,
    Duration timeBudget = const Duration(seconds: 5),
  }) {
    if (draws < 1 ||
        draws > 4096 ||
        exactLimit < 0 ||
        exactLimit > 64 ||
        nodeBudget < 1 ||
        nodeBudget > 5000000 ||
        timeBudget <= Duration.zero ||
        hardRanges.length > 32 ||
        hints.length > 8)
      throw ArgumentError('Invalid belief budget');
    final s = observation._state;
    if (!s.dummyExposed) throw ArgumentError('Dummy not exposed');
    final c = s.contract!, a = c.declarer.next, b = c.dummy.next;
    if ([
      ...hardRanges,
      ...hints.map((h) => h.range),
    ].any((r) => r.seat != a && r.seat != b)) {
      throw ArgumentError('Only defender constraints supported');
    }
    final known = <Seat, Set<Card>>{
      c.declarer: {...s.deal.hands[c.declarer]!},
      c.dummy: {...s.deal.hands[c.dummy]!},
      a: {},
      b: {},
    };
    final voids = {a: <Suit>{}, b: <Suit>{}};
    final history = <Card>[];
    Suit? led;
    for (final ev in s.events) {
      final action = ev.action as CardAction;
      if (history.length % 4 == 0) led = action.card.suit;
      if (action.card.suit != led) voids[action.handOwner]?.add(led!);
      history.add(action.card);
      known[action.handOwner]!.add(action.card);
    }
    final unknown = [
      for (final suit in Suit.values)
        for (final rank in Rank.values)
          if (!known.values.any((h) => h.contains(Card(suit, rank))))
            Card(suit, rank),
    ];
    final groups = [
      for (final suit in Suit.values)
        unknown.where((card) => card.suit == suit).toList(),
    ];
    final assumptions = sha256
        .convert(
          utf8.encode(
            jsonEncode({
              'model': 'uniform-legal-allocation-v1',
              'contract': c.label,
              'declarer': c.declarer.letter,
              'knownDeclaringHands': {
                for (final seat in [c.declarer, c.dummy])
                  seat.letter: known[seat]!.map((c) => c.code).toList()..sort(),
              },
              'history': s.events.map((e) => e.canonical).toList(),
              'hard': hardRanges.map((r) => r._json()).toList(),
              'hints': hints.map((h) => h._json()).toList(),
            }),
          ),
        )
        .toString();
    final watch = Stopwatch()..start();
    var nodes = 0;
    int? support;
    void tick() {
      if (watch.elapsed >= timeBudget) throw const _BeliefLimit('TIME_LIMIT');
      if (nodes >= nodeBudget) throw const _BeliefLimit('NODE_LIMIT');
      nodes++;
    }

    ConditionalBelief unknownResult(String reason) => ConditionalBelief._(
      ConditionalBeliefStatus.unknown,
      reason,
      support,
      0,
      nodes,
      seed,
      assumptions,
      [],
      null,
    );
    bool accepts(Seat seat, Suit? suit, int value) => hardRanges
        .where((r) => r.seat == seat && r.suit == suit)
        .every((r) => r._matches(value));
    try {
      final choices = <List<_BeliefChoice>>[];
      // Void in the public history forces all still-unplayed cards in that
      // suit away from the defender; earlier played cards stay in known.
      for (final suit in Suit.values) {
        final group = groups[suit.index], list = <_BeliefChoice>[];
        final ka = _feature(known[a]!, suit), kb = _feature(known[b]!, suit);
        for (var mask = 0; mask < (1 << group.length); mask++) {
          tick();
          if (voids[a]!.contains(suit) && mask != 0 ||
              voids[b]!.contains(suit) && mask != (1 << group.length) - 1)
            continue;
          final count = _countBits(mask);
          if (!accepts(a, suit, ka + count) ||
              !accepts(b, suit, kb + group.length - count))
            continue;
          var h = 0;
          for (var j = 0; j < group.length; j++)
            if (mask & (1 << j) != 0) h += _hcp(group[j]);
          list.add(_BeliefChoice(mask, count, h));
        }
        choices.add(list);
      }
      final need = 13 - known[a]!.length,
          baseA = _handHcp(known[a]!),
          baseB = _handHcp(known[b]!),
          totalUnknownHcp = _handHcp(unknown);
      final grouped = [for (var i = 0; i < 4; i++) <(int, int), int>{}];
      for (var i = 0; i < 4; i++) {
        for (final option in choices[i]) {
          final key = (option.count, option.hcp);
          grouped[i][key] = (grouped[i][key] ?? 0) + 1;
        }
      }
      final memo = <(int, int, int), int>{};
      int count(int suit, int n, int h) {
        if (n < 0 || n > need || h > totalUnknownHcp) return 0;
        if (suit == 4)
          return n == need &&
                  accepts(a, null, baseA + h) &&
                  accepts(b, null, baseB + totalUnknownHcp - h)
              ? 1
              : 0;
        final key = (suit, n, h);
        final cached = memo[key];
        if (cached != null) return cached;
        var total = 0;
        for (final entry in grouped[suit].entries) {
          tick();
          total +=
              entry.value * count(suit + 1, n + entry.key.$1, h + entry.key.$2);
        }
        memo[key] = total;
        return total;
      }

      final total = count(0, 0, 0);
      support = total;
      if (total == 0) return unknownResult('NO_COMPATIBLE_WORLDS');
      final exact = total <= exactLimit;
      final rng = Random(seed);
      final repeats = <int, int>{};
      final requested = exact ? total : draws;
      for (var i = 0; i < requested; i++) {
        tick();
        final rank = exact ? i : rng.nextInt(total);
        repeats[rank] = (repeats[rank] ?? 0) + 1;
      }
      final raw = <(TeachingPosition, int, BigInt)>[];
      for (final entry in repeats.entries) {
        var rank = entry.key, n = 0, h = 0;
        final selected = <Card>{};
        for (var suit = 0; suit < 4; suit++) {
          _BeliefChoice? chosen;
          for (final option in choices[suit]) {
            tick();
            final size = count(suit + 1, n + option.count, h + option.hcp);
            if (rank < size) {
              chosen = option;
              break;
            }
            rank -= size;
          }
          if (chosen == null) throw StateError('Unranking count mismatch');
          n += chosen.count;
          h += chosen.hcp;
          for (var j = 0; j < groups[suit].length; j++) {
            if (chosen.mask & (1 << j) != 0) selected.add(groups[suit][j]);
          }
        }
        final deal = Deal({
          c.declarer: known[c.declarer]!,
          c.dummy: known[c.dummy]!,
          a: {...known[a]!, ...selected},
          b: {
            ...known[b]!,
            ...unknown.where((card) => !selected.contains(card)),
          },
        });
        tick();
        final position = TeachingPosition.fromFixture(
          deal: deal,
          contract: c,
          history: history,
        );
        var likelihood = BigInt.one;
        for (final hint in hints) {
          final r = hint.range;
          likelihood *= BigInt.from(
            r._matches(_feature(deal.hands[r.seat]!, r.suit))
                ? hint.inside
                : hint.outside,
          );
        }
        raw.add((position, entry.value, likelihood));
      }
      tick();
      final sum = raw.fold<double>(0, (v, w) => v + w.$2 * w.$3.toDouble());
      final squares = raw.fold<double>(
        0,
        (v, w) => v + w.$2 * w.$3.toDouble() * w.$3.toDouble(),
      );
      return ConditionalBelief._(
        exact ? ConditionalBeliefStatus.exact : ConditionalBeliefStatus.sampled,
        null,
        total,
        requested,
        nodes,
        seed,
        assumptions,
        [
          for (final w in raw)
            WeightedWorld._(w.$1, w.$2, w.$3, w.$2 * w.$3.toDouble() / sum),
        ],
        exact ? null : sum * sum / squares,
      );
    } on _BeliefLimit catch (e) {
      return unknownResult(e.reason);
    } on RuleViolation {
      return unknownResult('CORE_REPLAY_MISMATCH');
    }
  }
}

/// Weighted perfect-information estimate only. On a sample it is NOT an upper
/// confidence bound for the full population, nor a single-dummy guarantee.
final class WeightedPimcEstimate {
  WeightedPimcEstimate._(
    this.beliefStatus,
    this.sampleDigest,
    this.targetTricks,
    Map<String, double> fractions,
  ) : makeFractions = Map.unmodifiable(fractions);
  final ConditionalBeliefStatus beliefStatus;
  final String sampleDigest;
  final int targetTricks;
  final Map<String, double> makeFractions;
  static Future<WeightedPimcEstimate?> estimate(
    ConditionalBelief belief,
    OfflineDdsSolver solver, {
    required int targetTricks,
    Duration timeBudget = const Duration(seconds: 30),
  }) async {
    if (targetTricks < 1 || targetTricks > 13 || timeBudget <= Duration.zero)
      throw ArgumentError('Invalid target or budget');
    final watch = Stopwatch()..start();
    if (belief.status == ConditionalBeliefStatus.unknown ||
        belief.worlds.length > 64)
      return null;
    final s = belief.worlds.first.position._state;
    if (s.turn!.isNS != s.contract!.declarer.isNS)
      throw ArgumentError('Declarer turn required');
    final fractions = {
      for (final card in s.legalCards(s.turn!)) card.code: 0.0,
    };
    for (final world in belief.worlds) {
      if (watch.elapsed >= timeBudget) return null;
      final result = await solver.solve(world.position);
      if (result.status != SolveStatus.doubleDummy ||
          watch.elapsed >= timeBudget)
        return null;
      for (final key in fractions.keys) {
        if (result.declarerTotalTricks[key]! >= targetTricks) {
          fractions[key] = fractions[key]! + world.probability;
        }
      }
    }
    return WeightedPimcEstimate._(
      belief.status,
      belief.sampleDigest,
      targetTricks,
      fractions.map((k, v) => MapEntry(k, v.clamp(0.0, 1.0).toDouble())),
    );
  }
}
