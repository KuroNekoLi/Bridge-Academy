part of '../bridge_coach_solver.dart';

enum ProofStatus { provenWithinScope, refutedWithinScope, unknown }

/// Uniform weights ONLY for explicitly enumerated, unweighted legal worlds.
/// No auction/lead likelihood model. Complete means no legal assignment omitted.
final class BeliefResult {
  BeliefResult._(
    List<TeachingPosition> worlds,
    this.complete,
    this.assignmentsExamined,
  ) : worlds = List.unmodifiable(worlds);
  final List<TeachingPosition> worlds;
  final bool complete;
  final int assignmentsExamined;
}

final class BeliefProvider {
  /// Uses only the declarer's initial cards, exposed dummy, and public history.
  /// No defender holding from the source fixture is used to constrain a world.
  static BeliefResult enumerate(
    TeachingPosition observation, {
    int assignmentBudget = 10000,
    int worldBudget = 64,
  }) {
    if (assignmentBudget < 1 ||
        assignmentBudget > 1000000 ||
        worldBudget < 1 ||
        worldBudget > 64) {
      throw ArgumentError('Invalid enumeration budget');
    }
    final s = observation._state;
    if (!s.dummyExposed) throw ArgumentError('Dummy not exposed');
    final c = s.contract!;
    final known = <Seat, Set<Card>>{
      c.declarer: {...s.deal.hands[c.declarer]!},
      c.dummy: {...s.deal.hands[c.dummy]!},
      c.declarer.next: {},
      c.dummy.next: {},
    };
    final history = <Card>[];
    for (final event in s.events) {
      final action = event.action as CardAction;
      history.add(action.card);
      known[action.handOwner]!.add(action.card);
    }
    final unknown = [
      for (final suit in Suit.values)
        for (final rank in Rank.values)
          if (!known.values.any((h) => h.contains(Card(suit, rank))))
            Card(suit, rank),
    ];
    final a = c.declarer.next;
    final b = c.dummy.next;
    final need = 13 - known[a]!.length;
    final worlds = <TeachingPosition>[];
    var examined = 0;
    var stopped = false;
    final chosen = <Card>{};
    void visit(int i) {
      if (stopped) return;
      if (chosen.length == need) {
        if (examined == assignmentBudget) {
          stopped = true;
          return;
        }
        examined++;
        final deal = Deal({
          c.declarer: known[c.declarer]!,
          c.dummy: known[c.dummy]!,
          a: {...known[a]!, ...chosen},
          b: {...known[b]!, ...unknown.where((card) => !chosen.contains(card))},
        });
        try {
          final world = TeachingPosition.fromFixture(
            deal: deal,
            contract: c,
            history: history,
          );
          if (worlds.length == worldBudget) {
            stopped = true;
            return;
          }
          worlds.add(world);
        } on RuleViolation {
          // Core rejects historical revokes, wrong hand, or invalid turn.
        }
        return;
      }
      if (i == unknown.length || chosen.length + unknown.length - i < need)
        return;
      chosen.add(unknown[i]);
      visit(i + 1);
      chosen.remove(unknown[i]);
      visit(i + 1);
    }

    visit(0);
    return BeliefResult._(worlds, !stopped, examined);
  }
}

/// A finite set of complete fixtures with exactly the same declarer observation.
/// Membership is explicitly scoped; a caller-supplied set is not proof of global coverage.
final class WorldSet {
  WorldSet(List<TeachingPosition> worlds)
    : _worlds = List.unmodifiable(worlds) {
    if (worlds.isEmpty || worlds.length > 64)
      throw ArgumentError('World count');
    final first = worlds.first._state;
    if (!first.dummyExposed) throw ArgumentError('Dummy not exposed');
    final c = first.contract!;
    final seen = <String>{};
    final history = first.events.map((e) => e.canonical).join('|');
    for (final p in worlds) {
      final s = p._state;
      if (s.contract!.label != c.label ||
          s.contract!.declarer != c.declarer ||
          s.turn != first.turn ||
          s.events.map((e) => e.canonical).join('|') != history ||
          !_same(s.hands[c.declarer]!, first.hands[c.declarer]!) ||
          !_same(s.hands[c.dummy]!, first.hands[c.dummy]!) ||
          !seen.add(s.deal.toPbn())) {
        throw ArgumentError('Incompatible or duplicate worlds');
      }
    }
  }
  final List<TeachingPosition> _worlds;
  int get count => _worlds.length;

  /// Private content identity, not an authorization token or public identifier.
  String get sha256Digest {
    final s = _worlds.first._state;
    final payload = jsonEncode({
      'contract': s.contract!.label,
      'declarer': s.contract!.declarer.letter,
      'events': s.events.map((e) => e.canonical).toList(),
      'worlds': _worlds.map((w) => w._state.deal.toPbn()).toList()..sort(),
    });
    return sha256.convert(utf8.encode(payload)).toString();
  }

  static bool _same(Set<Card> a, Set<Card> b) =>
      a.length == b.length && a.containsAll(b);
}

final class FiniteProof {
  FiniteProof._(
    this.status,
    this.nodes,
    this.worldCount,
    this.worldSetSha256,
    this.targetTricks,
    Map<String, String> policy,
    Map<String, ProofStatus> rootActions,
  ) : policy = Map.unmodifiable(policy),
      rootActions = Map.unmodifiable(rootActions);
  final ProofStatus status;
  final int nodes;
  final int worldCount;
  final String worldSetSha256;
  final int targetTricks;

  /// Public action suffix -> card code. Only emitted on successful proof.
  /// No hidden world ID is part of a policy key.
  final Map<String, String> policy;
  final Map<String, ProofStatus> rootActions;
}

final class _Branch {
  _Branch(this.status, [Map<String, String>? policy]) : policy = policy ?? {};
  final ProofStatus status;
  final Map<String, String> policy;
}

/// Exact minimax over a caller-defined finite world set. Defenders are
/// omniscient adversaries; declarer must use a single observation-based policy.
/// A refutation is scoped to this set/defense model, not a global verdict.
final class FiniteWorldVerifier {
  FiniteProof verify(
    WorldSet input, {
    required int targetTricks,
    int nodeBudget = 100000,
    Duration timeBudget = const Duration(seconds: 2),
  }) {
    if (targetTricks < 1 ||
        targetTricks > 13 ||
        nodeBudget < 1 ||
        nodeBudget > 1000000 ||
        timeBudget <= Duration.zero) {
      throw ArgumentError('Invalid proof budget');
    }
    final states = input._worlds.map((p) => p._state).toList();
    final root = states.first;
    final rootActions = <String, ProofStatus>{};
    var nodes = 0;
    final watch = Stopwatch()..start();
    final win = ProofStatus.provenWithinScope;
    final lose = ProofStatus.refutedWithinScope;
    final unknown = ProofStatus.unknown;
    _Branch visit(List<GameState> worlds, String path) {
      if (nodes >= nodeBudget || watch.elapsed >= timeBudget)
        return _Branch(unknown);
      nodes++;
      final s = worlds.first;
      if (s.isFinished) {
        final made = worlds.every(
          (w) =>
              w.tricks
                  .where((t) => t.winner.isNS == w.contract!.declarer.isNS)
                  .length >=
              targetTricks,
        );
        return _Branch(made ? win : lose);
      }
      // At every public history all worlds have the same turn.
      final owner = s.turn!;
      final ours = owner.isNS == s.contract!.declarer.isNS;
      final options = <Card>{
        for (final w in worlds) ...w.legalCards(owner),
      }.toList()..sort((a, b) => a.code.compareTo(b.code));
      if (ours &&
          worlds.any(
            (w) => !WorldSet._same(w.legalCards(owner), s.legalCards(owner)),
          )) {
        throw StateError('Inconsistent declarer observation');
      }
      var anyUnknown = false;
      _Branch? best;
      final defensePolicy = <String, String>{};
      for (final card in options) {
        final next = [
          for (final w in worlds)
            if (w.legalCards(owner).contains(card))
              BridgeGame.apply(w, CardAction(w.actorToPlay!, owner, card)),
        ];
        final child = visit(next, '$path/${card.code}');
        if (path.isEmpty) rootActions[card.code] = child.status;
        if (ours) {
          if (child.status == win && best == null) {
            best = _Branch(win, {path: card.code, ...child.policy});
            // Root evaluates all candidates for diagnosis; descendants can stop.
            if (path.isNotEmpty) return best;
          }
        } else {
          if (child.status == lose) return _Branch(lose);
          if (child.status == win) defensePolicy.addAll(child.policy);
        }
        if (child.status == unknown) anyUnknown = true;
      }
      if (ours) return best ?? _Branch(anyUnknown ? unknown : lose);
      return anyUnknown ? _Branch(unknown) : _Branch(win, defensePolicy);
    }

    if (13 - root.tricks.length > 4) {
      return FiniteProof._(
        unknown,
        0,
        input.count,
        input.sha256Digest,
        targetTricks,
        {},
        {},
      );
    }
    final result = visit(states, '');
    return FiniteProof._(
      result.status,
      nodes,
      input.count,
      input.sha256Digest,
      targetTricks,
      result.status == win ? result.policy : {},
      rootActions,
    );
  }
}

/// Perfect-information Monte Carlo *upper bound*, not a common policy.
/// Every world must solve successfully; no silent omission or random fallback.
final class PimcUpperBound {
  const PimcUpperBound._(
    this.worldCount,
    this.worldSetSha256,
    this.targetTricks,
    this.makeFractions,
  );
  final int worldCount;
  final String worldSetSha256;
  final int targetTricks;
  final Map<String, double> makeFractions;
  static Future<PimcUpperBound?> estimate(
    WorldSet input,
    OfflineDdsSolver solver, {
    required int targetTricks,
  }) async {
    if (targetTricks < 1 || targetTricks > 13)
      throw ArgumentError('Invalid target');
    final s = input._worlds.first._state;
    if (s.turn!.isNS != s.contract!.declarer.isNS) {
      throw ArgumentError('Only declarer decision supported');
    }
    final counts = {for (final c in s.legalCards(s.turn!)) c.code: 0};
    for (final world in input._worlds) {
      final r = await solver.solve(world);
      if (r.status != SolveStatus.doubleDummy) return null;
      for (final card in counts.keys.toList()) {
        if (r.declarerTotalTricks[card]! >= targetTricks)
          counts[card] = counts[card]! + 1;
      }
    }
    return PimcUpperBound._(
      input.count,
      input.sha256Digest,
      targetTricks,
      Map.unmodifiable(counts.map((k, v) => MapEntry(k, v / input.count))),
    );
  }
}
