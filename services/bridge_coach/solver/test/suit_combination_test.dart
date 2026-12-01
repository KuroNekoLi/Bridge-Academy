import 'dart:math';
import 'package:bridge_core/bridge_core.dart';
import 'package:bridge_coach_solver/bridge_coach_solver.dart';
import 'package:test/test.dart';

SuitProblem problem({
  String north = 'AQ',
  String south = '32',
  String missing = 'KJ',
  int target = 2,
  int losses = 0,
  int east = 13,
  int west = 13,
  int ne = 0,
  int se = 0,
  Seat lead = Seat.south,
  Seat? forbidden,
}) => SuitProblem(
  north: north,
  south: south,
  missing: missing,
  lead: lead,
  target: target,
  maxLosses: losses,
  eastVacancies: east,
  westVacancies: west,
  northEntries: ne,
  southEntries: se,
  forbiddenWinner: forbidden,
);

const order = '23456789TJQKA';
typedef Holdings = List<String>;

// Independent test-only state representation. Replay each supplied certificate
// in a fixed world against every legal defense. Never chooses from hidden ranks.
bool replay(SuitProblem p, Holdings start, Map<String, String> policy) {
  bool walk(
    Holdings hands,
    int leader,
    List<(int, String)> trick,
    int wins,
    int losses,
    int ne,
    int se,
    String path,
    bool chooseLead,
  ) {
    if (wins >= p.target) return true;
    if (losses > p.maxLosses ||
        (hands[0].isEmpty && hands[2].isEmpty && trick.isEmpty))
      return false;
    if (chooseLead) {
      final action = policy[path];
      if (action != 'N' && action != 'S') return false;
      final seat = action == 'N' ? 0 : 2;
      final cost = seat == leader ? 0 : 1;
      if (hands[seat].isEmpty || (seat == 0 ? ne : se) < cost) return false;
      return walk(
        hands,
        seat,
        [],
        wins,
        losses,
        ne - (seat == 0 ? cost : 0),
        se - (seat == 2 ? cost : 0),
        '$path/$action',
        false,
      );
    }
    final seat = (leader + trick.length) % 4;
    final options = hands[seat].isEmpty ? ['-'] : hands[seat].split('');
    bool branch(String card) {
      final next = [...hands];
      if (card != '-') next[seat] = next[seat].replaceFirst(card, '');
      final t = [...trick, (seat, card)];
      if (t.length < 4)
        return walk(
          next,
          leader,
          t,
          wins,
          losses,
          ne,
          se,
          '$path/$card',
          false,
        );
      final highest = t
          .reduce((a, b) => order.indexOf(a.$2) > order.indexOf(b.$2) ? a : b)
          .$1;
      if (highest % 2 == 1 && p.forbiddenWinner?.index == highest) return false;
      return walk(
        next,
        highest % 2 == 0 ? highest : -1,
        [],
        wins + (highest % 2 == 0 ? 1 : 0),
        losses + (highest % 2 == 1 ? 1 : 0),
        ne,
        se,
        '$path/$card',
        true,
      );
    }

    if (seat % 2 == 1) return options.every(branch);
    final selected = policy[path];
    return options.contains(selected) && branch(selected!);
  }

  return walk(
    start,
    p.lead.index,
    [],
    0,
    0,
    p.northEntries,
    p.southEntries,
    '',
    false,
  );
}

// Exhaustively try every subset of a small explicit set of worlds. A subset
// counts iff an observation-based strategy guarantees every member. This
// independent oracle uses AND/OR recursion rather than Pareto masks.
bool canGuarantee(SuitProblem p, List<Holdings> worlds, String first) {
  bool visit(
    List<Holdings> h,
    int leader,
    List<(int, String)> trick,
    int wins,
    int losses,
    int ne,
    int se,
    bool chooseLead,
    bool initial,
  ) {
    if (wins >= p.target) return true;
    if (losses > p.maxLosses ||
        (h.first[0].isEmpty && h.first[2].isEmpty && trick.isEmpty))
      return false;
    if (chooseLead) {
      return [0, 2].any((seat) {
        final cost = seat == leader ? 0 : 1;
        return h.first[seat].isNotEmpty &&
            (seat == 0 ? ne : se) >= cost &&
            visit(
              h,
              seat,
              [],
              wins,
              losses,
              ne - (seat == 0 ? cost : 0),
              se - (seat == 2 ? cost : 0),
              false,
              false,
            );
      });
    }
    final seat = (leader + trick.length) % 4;
    List<String> options(Holdings x) =>
        x[seat].isEmpty ? ['-'] : x[seat].split('');
    final moves = h.expand(options).toSet();
    bool branch(String card) {
      final next = <Holdings>[];
      for (final x in h.where((x) => options(x).contains(card))) {
        final copy = [...x];
        if (card != '-') copy[seat] = copy[seat].replaceFirst(card, '');
        next.add(copy);
      }
      final t = [...trick, (seat, card)];
      if (t.length < 4)
        return visit(next, leader, t, wins, losses, ne, se, false, false);
      final highest = t
          .reduce((a, b) => order.indexOf(a.$2) > order.indexOf(b.$2) ? a : b)
          .$1;
      if (highest % 2 == 1 && p.forbiddenWinner?.index == highest) return false;
      return visit(
        next,
        highest % 2 == 0 ? highest : -1,
        [],
        wins + (highest % 2 == 0 ? 1 : 0),
        losses + (highest % 2 == 1 ? 1 : 0),
        ne,
        se,
        true,
        false,
      );
    }

    if (initial) return moves.contains(first) && branch(first);
    return seat % 2 == 0 ? moves.any(branch) : moves.every(branch);
  }

  return visit(
    worlds,
    p.lead.index,
    [],
    0,
    0,
    p.northEntries,
    p.southEntries,
    false,
    true,
  );
}

List<Holdings> enumerateSlots(SuitProblem p) {
  // Label each non-suit unknown individually. Every full assignment has
  // equal weight; repeated suit holdings are intentionally retained.
  final other = p.eastVacancies + p.westVacancies - p.missing.length;
  if (other + p.missing.length > 8) throw ArgumentError('small test only');
  final out = <Holdings>[];
  for (var i = 0; i < (1 << (other + p.missing.length)); i++) {
    if (i.toRadixString(2).replaceAll('0', '').length != p.eastVacancies)
      continue;
    var e = '', w = '';
    for (var j = 0; j < p.missing.length; j++) {
      if (i & (1 << j) != 0) {
        e += p.missing[j];
      } else {
        w += p.missing[j];
      }
    }
    out.add([p.north, e, p.south, w]);
  }
  return out;
}

void main() {
  final solver = SuitCombinationSolver();
  test(
    'non-equivalent first actions: only ace keeps a positive robust chance',
    () {
      final p = problem(
        north: '82J',
        south: '6AT',
        missing: '57K',
        target: 2,
        ne: 1,
        se: 1,
      );
      final r = solver.solve(p);
      expect(r.status, SuitSolveStatus.exactWithinModel);
      expect(r.bestCards, ['A']);
      expect(r.actions['A']!.successWeight, 2704156);
      expect(r.actions['A']!.totalWeight, 10400600);
      expect(r.actions['6']!.successWeight, 0);
      expect(r.actions['T']!.successWeight, 0);
      expect(r.policy[''], 'A');
      final one = solver.solve(
        problem(
          north: '82J',
          south: '6AT',
          missing: '57K',
          target: 1,
          ne: 1,
          se: 1,
        ),
      );
      expect(one.guaranteesTarget, isTrue);
    },
  );
  test(
    'perfect-information success in three worlds is not a common policy',
    () {
      final p = problem(east: 2, west: 2);
      final worlds = enumerateSlots(p);
      final omniscient = worlds.where((w) => canGuarantee(p, [w], '2')).length;
      final r = solver.solve(p);
      expect(omniscient, 5);
      expect(r.actions['2']!.successWeight, 4);
      expect(r.actions['2']!.totalWeight, 6);
      expect(worlds.where((w) => replay(p, w, r.policy)).length, 4);
    },
  );

  test('all ties preserved; split forced 1-1 is certain', () {
    final r = solver.solve(problem(east: 1, west: 1));
    expect(r.status, SuitSolveStatus.exactWithinModel);
    expect(r.worldCount, 2);
    expect(r.bestCards, ['2', '3']);
    expect(r.guaranteesTarget, isTrue);
  });
  test('zero target probability not advertised as a best action', () {
    final r = solver.solve(problem(east: 2, west: 0));
    expect(r.status, SuitSolveStatus.exactWithinModel);
    expect(r.actions.values.every((v) => v.successWeight == 0), isTrue);
    expect(r.bestCard, isNull);
    expect(r.bestCards, isEmpty);
    expect(r.policy, isEmpty);
  });
  test(
    'vacancy weighted common policy differs from 3 of 4 double dummy worlds',
    () {
      final r = solver.solve(problem());
      expect(r.status, SuitSolveStatus.exactWithinModel);
      expect(r.worldCount, 4);
      expect(r.actions['2']!.successWeight, 5408312);
      expect(r.actions['2']!.totalWeight, 10400600);
      expect(r.guaranteesTarget, isFalse);
      expect(r.policy[''], r.bestCard);
    },
  );
  test(
    'external entries change feasibility; dangerous hand forbids conceding',
    () {
      final a = solver.solve(
        problem(north: 'KQ', south: '23', missing: 'AJ', target: 1, losses: 1),
      );
      final b = solver.solve(
        problem(
          north: 'KQ',
          south: '23',
          missing: 'AJ',
          target: 1,
          losses: 1,
          ne: 1,
          se: 1,
        ),
      );
      final c = solver.solve(
        problem(
          north: 'KQ',
          south: '23',
          missing: 'AJ',
          target: 1,
          losses: 1,
          ne: 1,
          se: 1,
          east: 2,
          west: 0,
          forbidden: Seat.east,
        ),
      );
      expect(a.bestCard, isNull);
      expect(b.guaranteesTarget, isTrue);
      expect(c.bestCard, isNull);
    },
  );
  test('three top cards, all three equivalent leads', () {
    final r = solver.solve(
      problem(north: 'AKQ', south: '234', missing: 'JT9', target: 3),
    );
    expect(r.guaranteesTarget, isTrue);
    expect(r.bestCards, ['2', '3', '4']);
  });
  test('world, node, memo and time budgets fail closed', () {
    final p = problem();
    for (final r in [
      solver.solve(p, worldBudget: 1),
      solver.solve(p, nodeBudget: 1),
      solver.solve(p, memoPolicyBudget: 1),
      solver.solve(p, timeBudget: Duration(microseconds: 1)),
    ]) {
      expect(r.status, SuitSolveStatus.unknown);
      expect(r.actions, isEmpty);
      expect(r.policy, isEmpty);
      expect(r.bestCards, isEmpty);
      expect(r.guaranteesTarget, isFalse);
    }
  });
  test(
    'reject invalid ranks, overlap, impossible objective and defender on lead',
    () {
      expect(() => problem(north: 'AA'), throwsArgumentError);
      expect(() => problem(north: 'AK'), throwsArgumentError);
      expect(() => problem(target: 3), throwsArgumentError);
      expect(() => problem(lead: Seat.east), throwsArgumentError);
      expect(() => problem(east: 0, west: 1), throwsArgumentError);
      expect(() => problem(forbidden: Seat.south), throwsArgumentError);
      expect(() => problem(north: 'aq'), throwsArgumentError);
    },
  );
  test(
    'weighted oracle and independent certificate replay, 18 synthetic cases',
    () {
      final rng = Random(39);
      for (var i = 0; i < 18; i++) {
        final cards = '23456789TJQKA'.split('')..shuffle(rng);
        final p = problem(
          north: cards.take(2).join(),
          south: cards.skip(2).take(2).join(),
          missing: cards.skip(4).take(2).join(),
          target: 1 + i % 2,
          losses: i % 2,
          east: 1 + i % 2,
          west: 2,
          ne: i % 2,
          se: i % 2,
          forbidden: i % 3 == 0 ? Seat.west : null,
          lead: i % 2 == 0 ? Seat.north : Seat.south,
        );
        final worlds = enumerateSlots(p);
        final r = solver.solve(p);
        expect(r.status, SuitSolveStatus.exactWithinModel, reason: 'case $i');
        for (final action in r.actions.keys) {
          var best = 0;
          for (var mask = 1; mask < 1 << worlds.length; mask++) {
            final subset = [
              for (var j = 0; j < worlds.length; j++)
                if (mask & (1 << j) != 0) worlds[j],
            ];
            if (subset.length > best && canGuarantee(p, subset, action))
              best = subset.length;
          }
          expect(
            r.actions[action]!.successWeight,
            best,
            reason: 'case $i action $action',
          );
          expect(r.actions[action]!.totalWeight, worlds.length);
        }
        if (r.bestCard != null) {
          final replayed = worlds.where((w) => replay(p, w, r.policy)).length;
          expect(
            replayed,
            r.actions[r.bestCard]!.successWeight,
            reason: 'case $i policy',
          );
        }
      }
    },
  );
}
