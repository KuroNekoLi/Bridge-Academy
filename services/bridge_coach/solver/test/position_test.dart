import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:bridge_core/bridge_core.dart';
import 'package:bridge_coach_solver/bridge_coach_solver.dart';
import 'package:test/test.dart';

GameState initial(Deal deal, Contract contract) => GameState.justDeclareStart(
  deal,
  contract.declarer,
  Vulnerability.none,
  contract,
);

GameState play(GameState s, Card card) =>
    BridgeGame.apply(s, CardAction(s.actorToPlay!, s.turn!, card));

// Test-only independent exhaustive search, using Core for ALL transitions.
int oracle(GameState s) {
  if (s.isFinished) {
    return s.tricks
        .where((t) => t.winner.isNS == s.contract!.declarer.isNS)
        .length;
  }
  final scores = s.legalCards(s.turn!).map((c) => oracle(play(s, c)));
  return s.turn!.isNS == s.contract!.declarer.isNS
      ? scores.reduce(max)
      : scores.reduce(min);
}

void main() {
  final python = Platform.environment['COACH_PYTHON'] ?? 'python3';
  final real = Platform.environment['COACH_DDS_REAL'] == '1';
  final worker = File('tool/position_worker.py').absolute.path;
  final solver = OfflineDdsSolver(python: python, worker: worker);
  final contract = Contract(
    level: 3,
    strain: Strain.notrump,
    declarer: Seat.north,
  );
  final deal = Deal.suitPerSeat();
  final fixture = TeachingPosition.fromFixture(
    deal: deal,
    contract: contract,
    history: [],
  );
  test('Core rejects a card from the wrong hand', () {
    expect(
      () => TeachingPosition.fromFixture(
        deal: deal,
        contract: contract,
        history: [const Card(Suit.clubs, Rank.ace)],
      ),
      throwsA(isA<RuleViolation>()),
    );
  });
  test('Core rejects revoke after a suited lead', () {
    final d = Deal.shuffled(seed: 42);
    final state = initial(d, contract);
    final lead = state.legalCards(state.turn!).first;
    final s = play(state, lead);
    final illegal = s.hands[s.turn!]!.difference(s.legalCards(s.turn!));
    expect(illegal, isNotEmpty);
    expect(
      () => TeachingPosition.fromFixture(
        deal: d,
        contract: contract,
        history: [lead, illegal.first],
      ),
      throwsA(isA<RuleViolation>()),
    );
  });
  test('missing executable returns UNKNOWN', () async {
    final r = await OfflineDdsSolver(
      python: '/nonexistent/coach-python',
      worker: worker,
    ).solve(fixture);
    expect(r.status, SolveStatus.unknown);
    expect(r.declarerTotalTricks, isEmpty);
  });
  test('invalid worker response fails closed; timeout is UNKNOWN', () async {
    final tmp = await Directory.systemTemp.createTemp('coach-test-');
    try {
      final fake = File('${tmp.path}/worker.py');
      await fake.writeAsString('import sys; sys.stdin.read(); print("{}")');
      final r = await OfflineDdsSolver(
        python: python,
        worker: fake.path,
      ).solve(fixture);
      expect(r.status, SolveStatus.unknown);
      await fake.writeAsString(
        'import sys,time; sys.stdin.read(); time.sleep(10)',
      );
      final timed = await OfflineDdsSolver(
        python: python,
        worker: fake.path,
        timeout: const Duration(milliseconds: 250),
      ).solve(fixture);
      expect(timed.status, SolveStatus.unknown);
      expect(timed.reason, 'TIMEOUT');
    } finally {
      await tmp.delete(recursive: true);
    }
  });
  test('worker cannot accept a non-teaching scope', () async {
    final p = await Process.start(python, [worker]);
    final out = p.stdout.transform(utf8.decoder).join();
    final err = p.stderr.transform(utf8.decoder).join();
    p.stdin.write(
      jsonEncode({'scope': 'LIVE_GAME', 'secret': 'PRIVATE_MARKER'}),
    );
    await p.stdin.close();
    expect(await p.exitCode, 2);
    expect(await out, isEmpty);
    expect(await err, 'COACH_DDS_FAILURE\n');
  });
  for (var i = 0; i < 12; i++) {
    test(
      'real DDS vs exhaustive Core oracle $i',
      () async {
        final c = Contract(
          level: 3,
          strain: Strain.values[i % 5],
          declarer: Seat.values[i % 4],
        );
        final d = Deal.shuffled(seed: 9031 + i);
        var s = initial(d, c);
        final history = <Card>[];
        final rng = Random(57 + i);
        final count = 40 + i % 4;
        for (var j = 0; j < count; j++) {
          final options = s.legalCards(s.turn!).toList();
          final card = options[rng.nextInt(options.length)];
          history.add(card);
          s = play(s, card);
        }
        final r = await solver.solve(
          TeachingPosition.fromFixture(deal: d, contract: c, history: history),
        );
        expect(r.status, SolveStatus.doubleDummy, reason: r.reason);
        expect(r.engineVersion, isNotNull);
        final expected = {
          for (final card in s.legalCards(s.turn!))
            card.code: oracle(play(s, card)),
        };
        expect(r.declarerTotalTricks, expected);
        print(
          'golden $i: DDS ${r.engineVersion}, seat ${s.turn!.letter}, '
          'partial ${s.currentTrick.length}, candidates ${expected.length}, '
          'sha ${r.binarySha256}',
        );
      },
      skip: !real,
      timeout: const Timeout(Duration(seconds: 30)),
    );
  }
  test('real DDS full board NT known 0 declarer tricks', () async {
    final r = await solver.solve(fixture);
    expect(r.status, SolveStatus.doubleDummy, reason: r.reason);
    expect(r.declarerTotalTricks.length, 13);
    expect(r.declarerTotalTricks.values.toSet(), {0});
  }, skip: !real);
  test('real DDS full board trump known 13 declarer tricks', () async {
    final r = await solver.solve(
      TeachingPosition.fromFixture(
        deal: deal,
        contract: const Contract(
          level: 7,
          strain: Strain.clubs,
          declarer: Seat.north,
        ),
        history: [],
      ),
    );
    expect(r.status, SolveStatus.doubleDummy, reason: r.reason);
    expect(r.declarerTotalTricks.values.toSet(), {13});
  }, skip: !real);
}
