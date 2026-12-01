import 'dart:io';
import 'package:bridge_core/bridge_core.dart';
import 'package:bridge_coach_solver/bridge_coach_solver.dart';
import 'package:test/test.dart';
import 'finite_world_test.dart' as f;
import 'conditional_belief_test.dart' as c;

final solver = AdvancedSingleDummySolver();
final verifier = FiniteWorldVerifier();

int won(GameState s) =>
    s.tricks.where((t) => t.winner.isNS == s.contract!.declarer.isNS).length;
GameState play(GameState s, Card card) =>
    BridgeGame.apply(s, CardAction(s.actorToPlay!, s.turn!, card));
GameState initial(Deal d, Contract c) =>
    GameState.justDeclareStart(d, c.declarer, Vulnerability.none, c);
GameState replay(Deal d, Contract c, List<Card> history) {
  var s = initial(d, c);
  for (final card in history) {
    s = play(s, card);
  }
  return s;
}

// Independent policy evaluator on a single known synthetic world. Declarer
// never reads hidden hands to choose; every possible defense is traversed.
bool certificate(
  GameState s,
  int target,
  Map<String, String> policy, [
  String path = '',
]) {
  if (won(s) >= target) return true;
  if (s.isFinished || won(s) + 13 - s.tricks.length < target) return false;
  final cards = s.legalCards(s.turn!);
  if (s.turn!.isNS == s.contract!.declarer.isNS) {
    final selected = cards.where((card) => card.code == policy[path]).toList();
    if (selected.length != 1) return false;
    final card = selected.single;
    return certificate(play(s, card), target, policy, '$path/${card.code}');
  }
  return cards.every(
    (card) => certificate(play(s, card), target, policy, '$path/${card.code}'),
  );
}

void main() {
  test(
    'real DDS tightens full 3NT upper bound but supplies no executable policy',
    () async {
      final hint = BeliefHint(
        BeliefRange(Seat.west, min: 8, max: 12, evidence: 'synthetic'),
        inside: 3,
        outside: 1,
      );
      final belief = ConditionalBeliefProvider.build(
        c.opening(),
        draws: 8,
        seed: 56,
        hints: [hint],
      );
      final weights = belief.worlds
          .map((w) => w.exactLikelihood * BigInt.from(w.multiplicity))
          .toList();
      final engine = OfflineDdsSolver(
        python: Platform.environment['COACH_PYTHON'] ?? 'python3',
        worker: File('tool/position_worker.py').absolute.path,
      );
      final r = await solver.solveWithDdsBounds(
        belief.asWorldSet(),
        engine,
        targetTricks: 9,
        weights: weights,
      );
      expect(r.status, SharedSearchStatus.boundedWithinScope, reason: r.reason);
      expect(r.actions.keys.toSet(), {'D2', 'D4'});
      expect(
        r.actions.values.every(
          (a) => a.lowerWeight == BigInt.zero && a.policy.isEmpty,
        ),
        isTrue,
      );
      expect(r.actions.values.every((a) => a.upperFraction == 5 / 6), isTrue);
      expect(r.optimalCards, isEmpty);
      print(
        'full 3NT genuine DDS bounded: ${r.actions.map((k, a) => MapEntry(k, [a.lowerFraction, a.upperFraction]))}',
      );
    },
    skip: Platform.environment['COACH_DDS_REAL'] != '1',
    timeout: Timeout(Duration(seconds: 45)),
  );
  test(
    'true DDS 100% upper does not override weighted 75% common strategy',
    () async {
      final w = WorldSet(
        BeliefProvider.enumerate(f.fixture()).worlds.take(2).toList(),
      );
      final engine = OfflineDdsSolver(
        python: Platform.environment['COACH_PYTHON'] ?? 'python3',
        worker: File('tool/position_worker.py').absolute.path,
      );
      final r = await solver.solveWithDdsBounds(
        w,
        engine,
        targetTricks: 7,
        maxPlies: 52,
        weights: [BigInt.one, BigInt.from(3)],
      );
      expect(r.status, SharedSearchStatus.exactWithinScope, reason: r.reason);
      expect(r.actions['CK']!.lowerFraction, .75);
      expect(r.actions['CK']!.upperFraction, .75);
      expect(
        r.objectiveSha256,
        isNot(
          solver
              .solve(
                w,
                targetTricks: 7,
                weights: [BigInt.one, BigInt.from(3)],
                timeBudget: Duration(seconds: 30),
              )
              .objectiveSha256,
        ),
      );
      final broken = await solver.solveWithDdsBounds(
        w,
        OfflineDdsSolver(python: '/nonexistent/coach-python', worker: 'unused'),
        targetTricks: 7,
      );
      expect(broken.status, SharedSearchStatus.unknown);
      expect(broken.reason, 'DDS_FAILURE');
      expect(broken.actions, isEmpty);
    },
    skip: Platform.environment['COACH_DDS_REAL'] != '1',
  );

  test(
    'strategy fusion with explicit unequal masses; no fabricated guarantee',
    () {
      final b = BeliefProvider.enumerate(f.fixture());
      final w = WorldSet(b.worlds.take(2).toList());
      final r = solver.solve(
        w,
        targetTricks: 7,
        weights: [BigInt.one, BigInt.from(3)],
      );
      expect(r.status, SharedSearchStatus.exactWithinScope, reason: r.reason);
      expect(r.actions['CK']!.lowerWeight, BigInt.from(3));
      expect(r.actions['CK']!.upperWeight, BigInt.from(3));
      expect(r.actions['CK']!.lowerFraction, .75);
      expect(r.actions['CK']!.policy[''], 'CK');
      expect(r.totalWeight, BigInt.from(4));
      final guarantee = solver.solve(w, targetTricks: 6);
      expect(guarantee.status, SharedSearchStatus.exactWithinScope);
      expect(
        guarantee.actions.values.any((a) => a.lowerWeight == BigInt.two),
        isTrue,
      );
      print(
        'fusion weighted CK 3/4; nodes ${r.nodes}, cache hits ${r.cacheHits}',
      );
    },
  );
  test('all root actions match exhaustive subset oracle for four worlds', () {
    final b = BeliefProvider.enumerate(f.fixture());
    final worlds = b.worlds.take(4).toList();
    final weights = [1, 2, 4, 8].map(BigInt.from).toList();
    final w = WorldSet(worlds);
    for (final target in [6, 7, 8]) {
      final r = solver.solve(w, targetTricks: target, weights: weights);
      expect(r.status, SharedSearchStatus.exactWithinScope, reason: r.reason);
      final expected = {for (final k in r.actions.keys) k: BigInt.zero};
      for (var mask = 1; mask < 16; mask++) {
        final subset = [
          for (var i = 0; i < 4; i++)
            if (mask & (1 << i) != 0) worlds[i],
        ];
        final mass = [
          for (var i = 0; i < 4; i++)
            if (mask & (1 << i) != 0) weights[i],
        ].reduce((a, b) => a + b);
        final proof = verifier.verify(WorldSet(subset), targetTricks: target);
        for (final k in expected.keys.toList()) {
          final status = proof.rootActions[k];
          expect(status, isNot(ProofStatus.unknown));
          if (status == ProofStatus.provenWithinScope && mass > expected[k]!)
            expected[k] = mass;
        }
      }
      expect(r.actions.map((k, a) => MapEntry(k, a.lowerWeight)), expected);
      expect(r.actions.map((k, a) => MapEntry(k, a.upperWeight)), expected);
    }
  });
  test('independent fixed-world replay of every positive root certificate', () {
    final d = f.deal, contract = f.contract, hist = f.history;
    final known = replay(d, contract, hist);
    final hidden = [...known.hands[Seat.east]!, ...known.hands[Seat.west]!]
      ..sort((a, b) => a.code.compareTo(b.code));
    final deals = <Deal>[], positions = <TeachingPosition>[];
    for (var mask = 0; mask < 1 << hidden.length; mask++) {
      if (mask.toRadixString(2).replaceAll('0', '').length !=
          known.hands[Seat.east]!.length)
        continue;
      final initialHands = {
        for (final seat in Seat.values) seat: {...d.hands[seat]!},
      };
      initialHands[Seat.east]!.removeAll(hidden);
      initialHands[Seat.west]!.removeAll(hidden);
      for (var i = 0; i < hidden.length; i++) {
        initialHands[mask & (1 << i) != 0 ? Seat.east : Seat.west]!.add(
          hidden[i],
        );
      }
      final candidate = Deal(initialHands);
      try {
        positions.add(
          TeachingPosition.fromFixture(
            deal: candidate,
            contract: contract,
            history: hist,
          ),
        );
        deals.add(candidate);
      } on RuleViolation {
        continue;
      }
    }
    expect(deals.length, 20);
    final r = solver.solve(WorldSet(positions), targetTricks: 7);
    expect(r.status, SharedSearchStatus.exactWithinScope, reason: r.reason);
    for (final a in r.actions.values.where(
      (a) => a.lowerWeight > BigInt.zero,
    )) {
      final success = deals
          .where((d) => certificate(replay(d, contract, hist), 7, a.policy))
          .length;
      expect(BigInt.from(success), a.lowerWeight);
    }
    print(
      '20-world exact root: ${r.actions.map((k, a) => MapEntry(k, a.lowerWeight.toString()))}; nodes ${r.nodes}, hits ${r.cacheHits}',
    );
  });
  test(
    'depth bounds enclose exact values and monotone with increasing depth',
    () {
      final w = WorldSet(
        BeliefProvider.enumerate(f.fixture()).worlds.take(2).toList(),
      );
      final exact = solver.solve(w, targetTricks: 7);
      var last = solver.solve(w, targetTricks: 7, maxPlies: 1);
      expect(last.status, SharedSearchStatus.boundedWithinScope);
      for (final depth in [2, 4, 8, 12]) {
        final next = solver.solve(w, targetTricks: 7, maxPlies: depth);
        for (final k in exact.actions.keys) {
          expect(
            next.actions[k]!.lowerWeight >= last.actions[k]!.lowerWeight,
            isTrue,
          );
          expect(
            next.actions[k]!.upperWeight <= last.actions[k]!.upperWeight,
            isTrue,
          );
          expect(
            next.actions[k]!.lowerWeight <= exact.actions[k]!.lowerWeight,
            isTrue,
          );
          expect(
            next.actions[k]!.upperWeight >= exact.actions[k]!.upperWeight,
            isTrue,
          );
        }
        last = next;
      }
      expect(last.status, SharedSearchStatus.exactWithinScope);
    },
  );
  test('beyond four remaining tricks: exact 3C target after eight tricks', () {
    final d = Deal.suitPerSeat();
    const contract = Contract(
      level: 3,
      strain: Strain.clubs,
      declarer: Seat.north,
    );
    var s = initial(d, contract);
    final history = <Card>[];
    for (var i = 0; i < 32; i++) {
      final card = s.legalCards(s.turn!).first;
      history.add(card);
      s = play(s, card);
    }
    expect(won(s), 8);
    final w = WorldSet([
      TeachingPosition.fromFixture(
        deal: d,
        contract: contract,
        history: history,
      ),
    ]);
    expect(verifier.verify(w, targetTricks: 9).status, ProofStatus.unknown);
    final r = solver.solve(w, targetTricks: 9, maxPlies: 4);
    expect(r.status, SharedSearchStatus.exactWithinScope);
    expect(r.optimalCards.length, 5);
    for (final a in r.actions.values) {
      expect(a.lowerFraction, 1);
      expect(certificate(s, 9, a.policy), isTrue);
    }
  });
  test('full 3NT after lead: bounded not a global proof', () {
    final b = ConditionalBeliefProvider.build(c.opening(), draws: 8, seed: 56);
    final r = solver.solveBelief(b, targetTricks: 9, maxPlies: 1);
    expect(r.status, SharedSearchStatus.boundedWithinScope);
    expect(r.actions.keys.toSet(), {'D2', 'D4'});
    expect(
      r.actions.values.every(
        (a) => a.lowerFraction == 0 && a.upperFraction == 1,
      ),
      isTrue,
    );
    expect(r.optimalCards, isEmpty);
    expect(r.totalWeight, BigInt.from(8));
  });
  test(
    'exact integer likelihood and multiplicity preserved from conditional belief',
    () {
      final hint = BeliefHint(
        BeliefRange(Seat.west, min: 0, max: 37, evidence: 'synthetic'),
        inside: 99,
        outside: 1,
      );
      final b = ConditionalBeliefProvider.build(
        f.fixture(),
        hints: List.filled(8, hint),
      );
      final expected = BigInt.from(99).pow(8);
      expect(b.worlds.every((w) => w.exactLikelihood == expected), isTrue);
      final r = solver.solveBelief(b, targetTricks: 7, maxPlies: 1);
      expect(r.totalWeight, expected * BigInt.from(20));
      expect(r.status, SharedSearchStatus.boundedWithinScope);
      final sampled = ConditionalBeliefProvider.build(
        f.fixture(),
        hints: List.filled(8, hint),
        exactLimit: 0,
        draws: 100,
      );
      expect(
        solver.solveBelief(sampled, targetTricks: 7, maxPlies: 1).totalWeight,
        expected * BigInt.from(100),
      );
    },
  );
  test(
    'scope digest binds weights, objective and budgets; stable when reordered',
    () {
      final w = BeliefProvider.enumerate(f.fixture()).worlds.take(2).toList();
      final a = solver.solve(
        WorldSet(w),
        targetTricks: 7,
        weights: [BigInt.one, BigInt.two],
      );
      final b = solver.solve(
        WorldSet(w.reversed.toList()),
        targetTricks: 7,
        weights: [BigInt.two, BigInt.one],
      );
      expect(a.objectiveSha256, b.objectiveSha256);
      expect(
        a.actions.map((k, v) => MapEntry(k, v.lowerWeight)),
        b.actions.map((k, v) => MapEntry(k, v.lowerWeight)),
      );
      expect(
        a.objectiveSha256,
        isNot(solver.solve(WorldSet(w), targetTricks: 6).objectiveSha256),
      );
      expect(
        a.objectiveSha256,
        isNot(
          solver
              .solve(WorldSet(w), targetTricks: 7, maxPlies: 1)
              .objectiveSha256,
        ),
      );
    },
  );
  test('resource limits fail closed; invalid weights rejected', () {
    final w = WorldSet(
      BeliefProvider.enumerate(f.fixture()).worlds.take(2).toList(),
    );
    for (final r in [
      solver.solve(w, targetTricks: 7, nodeBudget: 1),
      solver.solve(w, targetTricks: 7, timeBudget: Duration(microseconds: 1)),
      solver.solve(w, targetTricks: 7, memoDecisionBudget: 1),
      solver.solve(w, targetTricks: 7, frontierBudget: 1),
    ]) {
      expect(r.status, SharedSearchStatus.unknown, reason: r.reason);
      expect(r.actions, isEmpty);
      expect(r.optimalCards, isEmpty);
    }
    expect(
      () =>
          solver.solve(w, targetTricks: 7, weights: [BigInt.zero, BigInt.one]),
      throwsArgumentError,
    );
    expect(
      () => solver.solve(w, targetTricks: 7, maxPlies: 0),
      throwsArgumentError,
    );
  });
}
