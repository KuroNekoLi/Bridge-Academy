part of '../bridge_coach_solver.dart';

/// Abstract one-suit game, NOT a complete bridge deal. N/S are declaring
/// hands; E/W defend. A void passes; no ruffs, side-suit winners or discards.
/// After a defensive win, regaining the lead requires one external entry.
/// When N/S win, moving to the other hand also costs one external entry.
enum SuitSolveStatus { exactWithinModel, unknown }

final class SuitProblem {
  SuitProblem({
    required this.north,
    required this.south,
    required this.missing,
    required this.lead,
    required this.target,
    required this.maxLosses,
    this.northEntries = 0,
    this.southEntries = 0,
    this.eastVacancies = 13,
    this.westVacancies = 13,
    this.forbiddenWinner,
  }) {
    final n = _mask(north), s = _mask(south), m = _mask(missing);
    if ((n & s | n & m | s & m) != 0 ||
        !lead.isNS ||
        (lead == Seat.north ? n : s) == 0 ||
        target < 1 ||
        target > (north.length > south.length ? north.length : south.length) ||
        maxLosses < 0 ||
        maxLosses > 13 ||
        northEntries < 0 ||
        northEntries > 13 ||
        southEntries < 0 ||
        southEntries > 13 ||
        eastVacancies < 0 ||
        eastVacancies > 13 ||
        westVacancies < 0 ||
        westVacancies > 13 ||
        eastVacancies + westVacancies < missing.length ||
        (forbiddenWinner != null && forbiddenWinner!.isNS)) {
      throw ArgumentError('Invalid isolated suit problem');
    }
  }

  /// Ranks not listed in any of the three strings are already absent.
  /// Strings are uppercase bridge rank symbols; no duplicate ranks.
  final String north, south, missing;
  final Seat lead;
  final int target, maxLosses, northEntries, southEntries;

  /// Number of unknown-card slots in each defender's whole hand.
  /// All other unknown cards are exchangeable under this conditional prior.
  final int eastVacancies, westVacancies;
  final Seat? forbiddenWinner;
  static int _mask(String ranks) {
    var value = 0;
    for (final symbol in ranks.split('')) {
      final rank = Rank.fromSymbol(symbol);
      if (rank.symbol != symbol) throw ArgumentError('Use uppercase ranks');
      final bit = 1 << rank.index;
      if (value & bit != 0) throw ArgumentError('Duplicate rank');
      value |= bit;
    }
    return value;
  }
}

final class SuitMoveValue {
  const SuitMoveValue(this.successWeight, this.totalWeight);
  final int successWeight, totalWeight;
  double get probability => successWeight / totalWeight;
}

final class SuitResult {
  SuitResult._(
    this.status,
    this.reason,
    this.worldCount,
    this.nodes,
    Map<String, SuitMoveValue> actions,
    this.bestCard,
    Map<String, String> policy,
  ) : actions = Map.unmodifiable(actions),
      policy = Map.unmodifiable(policy);
  final SuitSolveStatus status;
  final String? reason;
  final int worldCount, nodes;
  final Map<String, SuitMoveValue> actions;
  final String? bestCard;

  /// All tied positive-mass first actions, not only the deterministic pick.
  List<String> get bestCards {
    if (bestCard == null) return const [];
    final score = actions[bestCard]!.successWeight;
    return List.unmodifiable(
      actions.keys.where((k) => actions[k]!.successWeight == score),
    );
  }

  bool get guaranteesTarget =>
      bestCard != null &&
      actions[bestCard]!.successWeight == actions[bestCard]!.totalWeight;

  /// Public action suffix -> next choice, only for selected successful worlds.
  /// Ranks, '-' (void), 'N'/'S' (lead selection) are path tokens. No hidden IDs.
  /// This is a partial success certificate; failed worlds may lack continuation.
  final Map<String, String> policy;
}

final class _SuitWorld {
  const _SuitWorld(this.east, this.west, this.weight);
  final int east, west, weight;
}

final class _SuitOutcome {
  const _SuitOutcome(this.mask, this.policy);
  final BigInt mask;
  final Map<String, String> policy;
}

final class _SuitBudget implements Exception {
  const _SuitBudget(this.reason);
  final String reason;
}

int _countBits(int n) {
  var c = 0;
  while (n != 0) {
    n &= n - 1;
    c++;
  }
  return c;
}

int _choose(int n, int k) {
  if (k < 0 || k > n) return 0;
  var v = 1;
  for (var i = 1; i <= k; i++) {
    v = v * (n - i + 1) ~/ i;
  }
  return v;
}

Iterable<int> _ranks(int mask) sync* {
  for (var i = 0; i < 13; i++) if (mask & (1 << i) != 0) yield i;
}

String _symbol(int rank) => rank < 0 ? '-' : Rank.values[rank].symbol;

/// Exact optimization of the probability mass on which one common policy
/// succeeds against EVERY legal defender continuation in that world.
/// Defenders may know all ranks; no behavioural likelihood is implied.
/// Pareto frontiers of achievable world sets avoid strategy fusion.
final class SuitCombinationSolver {
  SuitResult solve(
    SuitProblem p, {
    int worldBudget = 64,
    int nodeBudget = 100000,
    int frontierBudget = 128,
    int memoPolicyBudget = 1000000,
    Duration timeBudget = const Duration(seconds: 3),
  }) {
    if (worldBudget < 1 ||
        worldBudget > 64 ||
        nodeBudget < 1 ||
        nodeBudget > 1000000 ||
        frontierBudget < 1 ||
        frontierBudget > 1024 ||
        memoPolicyBudget < 1 ||
        memoPolicyBudget > 5000000 ||
        timeBudget <= Duration.zero) {
      throw ArgumentError('Invalid suit search budget');
    }
    final watch = Stopwatch()..start();
    final n = SuitProblem._mask(p.north),
        s = SuitProblem._mask(p.south),
        missing = SuitProblem._mask(p.missing);
    final worlds = <_SuitWorld>[];
    var nodes = 0;
    var storedDecisions = 0;
    SuitResult unknown(String reason) => SuitResult._(
      SuitSolveStatus.unknown,
      reason,
      worlds.length,
      nodes,
      {},
      null,
      {},
    );
    try {
      // Every subset of the unknown suit belongs to East; the rest to West.
      // Conditional weight C(other unknown cards, unoccupied East slots).
      final other = p.eastVacancies + p.westVacancies - p.missing.length;
      var e = missing;
      while (true) {
        final w = missing ^ e;
        final weight = _choose(other, p.eastVacancies - _countBits(e));
        if (weight > 0 && _countBits(w) <= p.westVacancies) {
          if (worlds.length == worldBudget)
            throw const _SuitBudget('WORLD_LIMIT');
          worlds.add(_SuitWorld(e, w, weight));
        }
        if (e == 0) break;
        e = (e - 1) & missing;
      }
      if (worlds.isEmpty)
        throw ArgumentError('No compatible suit distributions');
      final all = (BigInt.one << worlds.length) - BigInt.one;
      final zero = BigInt.zero;
      int mass(BigInt mask) {
        var value = 0;
        for (var i = 0; i < worlds.length; i++) {
          if (mask & (BigInt.one << i) != zero) value += worlds[i].weight;
        }
        return value;
      }

      final total = mass(all);
      final memo = <String, List<_SuitOutcome>>{};
      void budget() {
        if (watch.elapsed >= timeBudget) throw const _SuitBudget('TIME_LIMIT');
      }

      void insert(List<_SuitOutcome> list, _SuitOutcome x) {
        budget();
        if (list.any((y) => (x.mask & y.mask) == x.mask)) return;
        list.removeWhere((y) => (x.mask & y.mask) == y.mask);
        if (list.length >= frontierBudget)
          throw const _SuitBudget('FRONTIER_LIMIT');
        list.add(x);
      }

      Map<String, String> prepend(
        String action,
        Map<String, String> tail, {
        bool choose = false,
      }) => {
        if (choose) '': action,
        for (final e in tail.entries) '/$action${e.key}': e.value,
      };
      // All active worlds share the public suit history. Defenders' played
      // ranks are removed from the respective initial holdings.
      List<_SuitOutcome> visit(
        int hn,
        int hs,
        int pe,
        int pw,
        BigInt active,
        int leader,
        int step,
        int high,
        int winner,
        int won,
        int lost,
        int en,
        int es,
      ) {
        budget();
        if (won >= p.target) return [_SuitOutcome(active, {})];
        if (lost > p.maxLosses ||
            won +
                    (_countBits(hn) > _countBits(hs)
                        ? _countBits(hn)
                        : _countBits(hs)) +
                    (step > 0 ? 1 : 0) <
                p.target)
          return [_SuitOutcome(zero, {})];
        if (step == -1 && hn == 0 && hs == 0) return [_SuitOutcome(zero, {})];
        final key =
            '$hn,$hs,$pe,$pw,$active,$leader,$step,$high,$winner,$won,$lost,$en,$es';
        final cached = memo[key];
        if (cached != null) return cached;
        if (nodes >= nodeBudget) throw const _SuitBudget('NODE_LIMIT');
        nodes++;
        final result = <_SuitOutcome>[];
        if (step == -1) {
          for (final next in [0, 2]) {
            if ((next == 0 ? hn : hs) == 0) continue;
            final cost = leader == next ? 0 : 1;
            if ((next == 0 ? en : es) < cost) continue;
            final label = next == 0 ? 'N' : 'S';
            for (final child in visit(
              hn,
              hs,
              pe,
              pw,
              active,
              next,
              0,
              -1,
              -1,
              won,
              lost,
              en - (next == 0 ? cost : 0),
              es - (next == 2 ? cost : 0),
            )) {
              insert(
                result,
                _SuitOutcome(
                  child.mask,
                  prepend(label, child.policy, choose: true),
                ),
              );
            }
          }
        } else {
          final seat = (leader + step) % 4;
          List<_SuitOutcome> play(int rank, BigInt branch) {
            final bit = rank < 0 ? 0 : 1 << rank;
            final nn = seat == 0 ? hn ^ bit : hn,
                ss = seat == 2 ? hs ^ bit : hs;
            final ee = seat == 1 ? pe | bit : pe,
                ww = seat == 3 ? pw | bit : pw;
            final h = rank > high ? rank : high,
                w = rank > high ? seat : winner;
            if (step < 3)
              return visit(
                nn,
                ss,
                ee,
                ww,
                branch,
                leader,
                step + 1,
                h,
                w,
                won,
                lost,
                en,
                es,
              );
            final ours = w % 2 == 0;
            if (!ours && p.forbiddenWinner?.index == w)
              return [_SuitOutcome(zero, {})];
            return visit(
              nn,
              ss,
              ee,
              ww,
              branch,
              ours ? w : -1,
              -1,
              -1,
              -1,
              won + (ours ? 1 : 0),
              lost + (ours ? 0 : 1),
              en,
              es,
            );
          }

          if (seat % 2 == 0) {
            final holding = seat == 0 ? hn : hs;
            for (final rank in holding == 0 ? [-1] : _ranks(holding)) {
              for (final child in play(rank, active)) {
                insert(
                  result,
                  _SuitOutcome(
                    child.mask,
                    prepend(_symbol(rank), child.policy, choose: true),
                  ),
                );
              }
            }
          } else {
            final branches = <int, BigInt>{};
            for (var i = 0; i < worlds.length; i++) {
              final bit = BigInt.one << i;
              if (active & bit == zero) continue;
              final holding = seat == 1
                  ? worlds[i].east & ~pe
                  : worlds[i].west & ~pw;
              for (final rank in holding == 0 ? [-1] : _ranks(holding)) {
                branches[rank] = (branches[rank] ?? zero) | bit;
              }
            }
            // Defender may choose ANY legal card in each world. Combine
            // independent observable branches by intersecting successes,
            // retaining worlds that could not produce that branch.
            var combined = [_SuitOutcome(active, {})];
            final choices = branches.keys.toList()..sort();
            for (final rank in choices) {
              final branch = branches[rank]!;
              final children = play(rank, branch);
              final next = <_SuitOutcome>[];
              for (final prefix in combined) {
                for (final child in children) {
                  final mask = prefix.mask & (child.mask | (active ^ branch));
                  insert(
                    next,
                    _SuitOutcome(mask, {
                      ...prefix.policy,
                      ...prepend(_symbol(rank), child.policy),
                    }),
                  );
                }
              }
              combined = next;
            }
            for (final outcome in combined) insert(result, outcome);
          }
        }
        if (result.isEmpty) result.add(_SuitOutcome(zero, {}));
        storedDecisions += result.fold<int>(
          0,
          (sum, o) => sum + o.policy.length,
        );
        if (storedDecisions > memoPolicyBudget)
          throw const _SuitBudget('MEMO_POLICY_LIMIT');
        memo[key] = result;
        return result;
      }

      // Evaluate each first card separately; no hidden rank enters choice.
      final actions = <String, SuitMoveValue>{};
      String? best;
      _SuitOutcome? optimal;
      final lead = p.lead.index;
      for (final r in _ranks(lead == 0 ? n : s)) {
        final bit = 1 << r;
        final children = visit(
          lead == 0 ? n ^ bit : n,
          lead == 2 ? s ^ bit : s,
          0,
          0,
          all,
          lead,
          1,
          r,
          lead,
          0,
          0,
          p.northEntries,
          p.southEntries,
        );
        var top = children.first;
        for (final c in children) {
          if (mass(c.mask) > mass(top.mask)) top = c;
        }
        final label = _symbol(r);
        actions[label] = SuitMoveValue(mass(top.mask), total);
        if (optimal == null || mass(top.mask) > mass(optimal.mask)) {
          best = label;
          optimal = _SuitOutcome(
            top.mask,
            prepend(label, top.policy, choose: true),
          );
        }
      }
      return SuitResult._(
        SuitSolveStatus.exactWithinModel,
        null,
        worlds.length,
        nodes,
        actions,
        optimal!.mask == zero ? null : best,
        optimal.mask == zero ? {} : optimal.policy,
      );
    } on _SuitBudget catch (e) {
      return unknown(e.reason);
    }
  }
}
