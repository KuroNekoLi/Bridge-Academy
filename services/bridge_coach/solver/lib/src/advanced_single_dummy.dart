part of '../bridge_coach_solver.dart';

enum SharedSearchStatus { exactWithinScope, boundedWithinScope, unknown }

/// Integer masses avoid rounding-dependent dominance and ties.
/// A certificate stops when the target has already been attained.
/// Private offline evidence; not a global guarantee or a client API.
final class SharedActionBounds {
  SharedActionBounds._(
    this.lowerWeight,
    this.upperWeight,
    this.totalWeight,
    Map<String, String> policy,
  ) : policy = Map.unmodifiable(policy);
  final BigInt lowerWeight, upperWeight, totalWeight;
  final Map<String, String> policy;
  double get lowerFraction => lowerWeight.toDouble() / totalWeight.toDouble();
  double get upperFraction => upperWeight.toDouble() / totalWeight.toDouble();
  bool get exact => lowerWeight == upperWeight;
}

final class SharedSearchResult {
  SharedSearchResult._(
    this.status,
    this.reason,
    this.nodes,
    this.cacheHits,
    this.worldSetSha256,
    this.objectiveSha256,
    this.targetTricks,
    this.totalWeight,
    Map<String, SharedActionBounds> actions,
  ) : actions = Map.unmodifiable(actions);
  final SharedSearchStatus status;
  final String? reason;
  final int nodes, cacheHits, targetTricks;
  final String worldSetSha256, objectiveSha256;
  final BigInt totalWeight;
  final Map<String, SharedActionBounds> actions;

  /// Proven optimal first cards within the supplied scope, including ties.
  /// A zero attainable target is not recommended.
  List<String> get optimalCards {
    if (actions.isEmpty) return const [];
    final maxUpper = actions.values
        .map((a) => a.upperWeight)
        .reduce((a, b) => a > b ? a : b);
    if (maxUpper == BigInt.zero) return const [];
    return List.unmodifiable(
      actions.keys.where((k) => actions[k]!.lowerWeight == maxUpper),
    );
  }
}

final class _SharedLimit implements Exception {
  const _SharedLimit(this.reason);
  final String reason;
}

final class _SharedOutcome {
  const _SharedOutcome(this.mask, this.policy);
  final BigInt mask;
  final Map<String, String> policy;
}

final class _SharedFront {
  const _SharedFront(this.lower, this.upper);
  final List<_SharedOutcome> lower;
  final List<_SharedOutcome> upper;
}

/// Full-board information-set search inspired by achievable sets / alpha-mu.
/// Exact if lower and upper achievable masses meet. A horizon leaf is
/// pessimistic 0 and optimistic all active worlds, never an executable DDS
/// continuation. Every transition is Bridge Core. No hard four-trick cap.
/// Defenders know their world and may take any legal action.
final class AdvancedSingleDummySolver {
  SharedSearchResult solve(
    WorldSet input, {
    required int targetTricks,
    List<BigInt>? weights,
    int maxPlies = 52,
    int nodeBudget = 100000,
    int frontierBudget = 128,
    int memoDecisionBudget = 1000000,
    Duration timeBudget = const Duration(seconds: 5),
  }) {
    if (targetTricks < 1 ||
        targetTricks > 13 ||
        maxPlies < 1 ||
        maxPlies > 52 ||
        nodeBudget < 1 ||
        nodeBudget > 1000000 ||
        frontierBudget < 1 ||
        frontierBudget > 1024 ||
        memoDecisionBudget < 1 ||
        memoDecisionBudget > 5000000 ||
        timeBudget <= Duration.zero) {
      throw ArgumentError('Invalid shared search budget');
    }
    final root = input._worlds.first._state;
    if (root.turn!.isNS != root.contract!.declarer.isNS)
      throw ArgumentError('Declarer turn required');
    final massWeights = List<BigInt>.of(
      weights ?? List.filled(input.count, BigInt.one),
    );
    if (massWeights.length != input.count ||
        massWeights.any((w) => w <= BigInt.zero || w.bitLength > 128)) {
      throw ArgumentError('Invalid positive world weights');
    }
    final worldDigest = input.sha256Digest;
    final weightedIdentity = [
      for (var i = 0; i < input.count; i++)
        [input._worlds[i]._state.deal.toPbn(), massWeights[i].toString()],
    ]..sort((a, b) => a.first.compareTo(b.first));
    final objectiveDigest = sha256
        .convert(
          utf8.encode(
            jsonEncode({
              'model': 'shared-achievable-sets-v1',
              'worlds': worldDigest,
              'weights': weightedIdentity,
              'target': targetTricks,
              'maxPlies': maxPlies,
              'nodeBudget': nodeBudget,
              'frontierBudget': frontierBudget,
              'memoDecisionBudget': memoDecisionBudget,
              'timeBudgetMicros': timeBudget.inMicroseconds,
            }),
          ),
        )
        .toString();
    final zero = BigInt.zero, all = (BigInt.one << input.count) - BigInt.one;
    BigInt mass(BigInt mask) {
      var result = zero;
      for (var i = 0; i < input.count; i++)
        if (mask & (BigInt.one << i) != zero) result += massWeights[i];
      return result;
    }

    final total = mass(all), watch = Stopwatch()..start();
    var nodes = 0, hits = 0, stored = 0;
    final memo = <String, _SharedFront>{};
    void check() {
      if (watch.elapsed >= timeBudget) throw const _SharedLimit('TIME_LIMIT');
    }

    void insert(List<_SharedOutcome> front, _SharedOutcome outcome) {
      check();
      if (front.any((x) => (x.mask & outcome.mask) == outcome.mask)) return;
      front.removeWhere((x) => (x.mask & outcome.mask) == x.mask);
      if (front.length >= frontierBudget)
        throw const _SharedLimit('FRONTIER_LIMIT');
      front.add(outcome);
    }

    Map<String, String> prepend(
      String action,
      Map<String, String> policy, {
      bool choice = false,
    }) => {
      if (choice) '': action,
      for (final e in policy.entries) '/$action${e.key}': e.value,
    };
    _SharedFront terminal(BigInt lower, BigInt upper) => _SharedFront(
      [_SharedOutcome(lower, const {})],
      [_SharedOutcome(upper, const {})],
    );
    int won(GameState s) => s.tricks
        .where((t) => t.winner.isNS == s.contract!.declarer.isNS)
        .length;
    // Cache only within this invocation: fixed target, weights and root set.
    // Exact state (including partial trick, score, turn, all active hands).
    // Public history earlier than this state is irrelevant to the fixed
    // omniscient-defense model; policy suffixes can be reused safely.
    String key(Map<int, GameState> states, int depth) {
      final s = states.values.first;
      return jsonEncode([
        depth,
        s.turn?.letter,
        won(s),
        s.tricks.length,
        s.currentTrick.map((p) => [p.handOwner.letter, p.card.code]).toList(),
        for (final e in states.entries)
          [
            e.key,
            for (final seat in Seat.values)
              (e.value.hands[seat]!.map((c) => c.code).toList()..sort()),
          ],
      ]);
    }

    _SharedFront visit(Map<int, GameState> states, BigInt active, int depth) {
      check();
      final s = states.values.first;
      final count = won(s);
      if (count >= targetTricks) return terminal(active, active);
      if (count + 13 - s.tricks.length < targetTricks || s.isFinished)
        return terminal(zero, zero);
      if (depth == 0) return terminal(zero, active);
      final k = key(states, depth);
      final cached = memo[k];
      if (cached != null) {
        hits++;
        return cached;
      }
      if (nodes >= nodeBudget) throw const _SharedLimit('NODE_LIMIT');
      nodes++;
      final owner = s.turn!, ours = owner.isNS == s.contract!.declarer.isNS;
      final choices = <Card, Map<int, GameState>>{};
      for (final e in states.entries) {
        final legal = e.value.legalCards(owner);
        if (ours && !WorldSet._same(legal, s.legalCards(owner)))
          throw StateError('Observation mismatch');
        for (final card in legal) {
          (choices[card] ??= {})[e.key] = BridgeGame.apply(
            e.value,
            CardAction(e.value.actorToPlay!, owner, card),
          );
        }
      }
      final cards = choices.keys.toList()
        ..sort((a, b) => a.code.compareTo(b.code));
      final lower = <_SharedOutcome>[], upper = <_SharedOutcome>[];
      if (!ours) {
        lower.add(_SharedOutcome(active, {}));
        upper.add(_SharedOutcome(active, {}));
      }
      for (final card in cards) {
        final next = choices[card]!;
        var branch = zero;
        for (final i in next.keys) branch |= BigInt.one << i;
        final child = visit(next, branch, depth - 1);
        if (ours) {
          for (final x in child.lower)
            insert(
              lower,
              _SharedOutcome(
                x.mask,
                prepend(card.code, x.policy, choice: true),
              ),
            );
          for (final x in child.upper)
            insert(upper, _SharedOutcome(x.mask, const {}));
          // If one lower strategy wins all worlds, remaining choices cannot
          // improve this descendant frontier (root still evaluates all).
          if (lower.any((x) => x.mask == active)) {
            upper
              ..clear()
              ..add(_SharedOutcome(active, const {}));
            break;
          }
        } else {
          void combine(
            List<_SharedOutcome> front,
            List<_SharedOutcome> children,
            bool certificate,
          ) {
            final joined = <_SharedOutcome>[];
            for (final a in front)
              for (final b in children) {
                insert(
                  joined,
                  _SharedOutcome(
                    a.mask & (b.mask | (active ^ branch)),
                    certificate
                        ? {...a.policy, ...prepend(card.code, b.policy)}
                        : const {},
                  ),
                );
              }
            front
              ..clear()
              ..addAll(joined);
          }

          combine(lower, child.lower, true);
          combine(upper, child.upper, false);
          if (upper.length == 1 && upper.first.mask == zero) {
            lower
              ..clear()
              ..add(_SharedOutcome(zero, const {}));
            break;
          }
        }
      }
      stored += lower.fold<int>(0, (n, x) => n + x.policy.length);
      if (stored > memoDecisionBudget)
        throw const _SharedLimit('MEMO_POLICY_LIMIT');
      final result = _SharedFront(lower, upper);
      memo[k] = result;
      return result;
    }

    final actions = <String, SharedActionBounds>{};
    SharedSearchResult result(SharedSearchStatus status, String? reason) =>
        SharedSearchResult._(
          status,
          reason,
          nodes,
          hits,
          worldDigest,
          objectiveDigest,
          targetTricks,
          total,
          actions,
        );
    try {
      final cards = root.legalCards(root.turn!).toList()
        ..sort((a, b) => a.code.compareTo(b.code));
      for (final card in cards) {
        check();
        final states = {
          for (var i = 0; i < input.count; i++)
            i: BridgeGame.apply(
              input._worlds[i]._state,
              CardAction(root.actorToPlay!, root.turn!, card),
            ),
        };
        final front = visit(states, all, max(0, maxPlies - 1));
        final best = front.lower.reduce(
          (a, b) => mass(a.mask) >= mass(b.mask) ? a : b,
        );
        final upper = front.upper
            .map((x) => mass(x.mask))
            .reduce((a, b) => a >= b ? a : b);
        final lower = mass(best.mask);
        actions[card.code] = SharedActionBounds._(
          lower,
          upper,
          total,
          lower == zero ? {} : prepend(card.code, best.policy, choice: true),
        );
      }
      return result(
        actions.values.every((a) => a.exact)
            ? SharedSearchStatus.exactWithinScope
            : SharedSearchStatus.boundedWithinScope,
        actions.values.every((a) => a.exact) ? null : 'HORIZON',
      );
    } on _SharedLimit catch (e) {
      // No partial result silently advertised as a complete comparison.
      actions.clear();
      return result(SharedSearchStatus.unknown, e.reason);
    }
  }

  /// Intersects the observation-based horizon upper mass with the genuine
  /// perfect-information root upper mass. DDS never supplies a lower policy.
  /// This is root-bound tightening, not the full alpha-mu leaf evaluator.
  Future<SharedSearchResult> solveWithDdsBounds(
    WorldSet input,
    OfflineDdsSolver engine, {
    required int targetTricks,
    List<BigInt>? weights,
    int maxPlies = 1,
    int nodeBudget = 100000,
    int frontierBudget = 128,
    int memoDecisionBudget = 1000000,
    Duration timeBudget = const Duration(seconds: 30),
  }) async {
    final watch = Stopwatch()..start();
    final masses = List<BigInt>.of(
      weights ?? List.filled(input.count, BigInt.one),
    );
    final base = solve(
      input,
      targetTricks: targetTricks,
      weights: masses,
      maxPlies: maxPlies,
      nodeBudget: nodeBudget,
      frontierBudget: frontierBudget,
      memoDecisionBudget: memoDecisionBudget,
      timeBudget: timeBudget,
    );
    if (base.status == SharedSearchStatus.unknown) return base;
    SharedSearchResult failure(String reason) => SharedSearchResult._(
      SharedSearchStatus.unknown,
      reason,
      base.nodes,
      base.cacheHits,
      base.worldSetSha256,
      base.objectiveSha256,
      targetTricks,
      base.totalWeight,
      {},
    );
    final upper = {for (final card in base.actions.keys) card: BigInt.zero};
    final evidence = <List<Object>>[];
    String? binary;
    for (var i = 0; i < input.count; i++) {
      if (watch.elapsed >= timeBudget) return failure('DDS_TIME_LIMIT');
      final position = input._worlds[i];
      final r = await engine.solve(position);
      if (watch.elapsed >= timeBudget) return failure('DDS_TIME_LIMIT');
      if (r.status != SolveStatus.doubleDummy) return failure('DDS_FAILURE');
      binary ??= r.binarySha256;
      if (binary != r.binarySha256) return failure('DDS_BINARY_CHANGED');
      for (final card in upper.keys) {
        if (r.declarerTotalTricks[card]! >= targetTricks)
          upper[card] = upper[card]! + masses[i];
      }
      evidence.add([
        position._state.deal.toPbn(),
        {
          for (final card in (upper.keys.toList()..sort()))
            card: r.declarerTotalTricks[card],
        },
      ]);
    }
    evidence.sort((a, b) => (a.first as String).compareTo(b.first as String));
    final digest = sha256
        .convert(
          utf8.encode(
            jsonEncode({
              'base': base.objectiveSha256,
              'ddsVersion': '2.9.0',
              'binary': binary,
              'rootScores': evidence,
            }),
          ),
        )
        .toString();
    final actions = <String, SharedActionBounds>{};
    for (final entry in base.actions.entries) {
      final a = entry.value, dd = upper[entry.key]!;
      final bound = dd < a.upperWeight ? dd : a.upperWeight;
      if (bound < a.lowerWeight) return failure('DDS_CERTIFICATE_CONFLICT');
      actions[entry.key] = SharedActionBounds._(
        a.lowerWeight,
        bound,
        a.totalWeight,
        a.policy,
      );
    }
    final exact = actions.values.every((a) => a.exact);
    return SharedSearchResult._(
      exact
          ? SharedSearchStatus.exactWithinScope
          : SharedSearchStatus.boundedWithinScope,
      exact ? null : 'HORIZON_DDS_UPPER',
      base.nodes,
      base.cacheHits,
      base.worldSetSha256,
      digest,
      targetTricks,
      base.totalWeight,
      actions,
    );
  }

  /// Uses the represented integer likelihood factors and draw multiplicities.
  /// Proof remains scoped to the enumerated or sampled set, not the population.
  SharedSearchResult solveBelief(
    ConditionalBelief belief, {
    required int targetTricks,
    int maxPlies = 52,
    int nodeBudget = 100000,
    int frontierBudget = 128,
    int memoDecisionBudget = 1000000,
    Duration timeBudget = const Duration(seconds: 5),
  }) => solve(
    belief.asWorldSet(),
    targetTricks: targetTricks,
    weights: [
      for (final w in belief.worlds)
        w.exactLikelihood * BigInt.from(w.multiplicity),
    ],
    maxPlies: maxPlies,
    nodeBudget: nodeBudget,
    frontierBudget: frontierBudget,
    memoDecisionBudget: memoDecisionBudget,
    timeBudget: timeBudget,
  );
}
