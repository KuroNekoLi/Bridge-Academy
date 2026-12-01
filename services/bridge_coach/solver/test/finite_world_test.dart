import 'dart:io';
import 'package:bridge_core/bridge_core.dart';
import 'package:bridge_coach_solver/bridge_coach_solver.dart';
import 'package:test/test.dart';

// Independently generated synthetic full board, fixed for reproduction.
final deal = Deal.fromPbn(
  'N:K9863.AQT9.42.J6 QT75.K8.A965.Q74 A2.742.K7.AKT953 J4.J653.QJT83.82',
);
const contract = Contract(
  level: 1,
  strain: Strain.hearts,
  declarer: Seat.south,
);
final history =
    'DT,D4,D9,D7,DJ,D2,DA,DK,HK,H4,H3,HT,D6,CT,D8,HA,SK,ST,S2,SJ,CJ,C4,CA,C2,H2,H6,HQ,H8,S8,S5,SA,S4,C3,C8,C6,C7,D3,S6,D5,H7'
        .split(',')
        .map(
          (c) => Card(
            Suit.values.firstWhere((s) => s.pbn == c[0]),
            Rank.fromSymbol(c[1]),
          ),
        )
        .toList();
TeachingPosition fixture() => TeachingPosition.fromFixture(
  deal: deal,
  contract: contract,
  history: history,
);
WorldSet pair(BeliefResult b) => WorldSet([b.worlds[0], b.worlds[1]]);

void main() {
  final v = FiniteWorldVerifier();
  test('scope identity stable under world ordering; proof bound to scope', () {
    final b = BeliefProvider.enumerate(fixture());
    final w = pair(b);
    expect(w.sha256Digest, WorldSet([b.worlds[1], b.worlds[0]]).sha256Digest);
    expect(w.sha256Digest, isNot(WorldSet(b.worlds).sha256Digest));
    expect(v.verify(w, targetTricks: 7).worldSetSha256, w.sha256Digest);
  });
  test('full-game position exceeds the bounded exact search horizon', () {
    final first = TeachingPosition.fromFixture(
      deal: deal,
      contract: contract,
      history: history.sublist(0, 1),
    );
    final result = v.verify(WorldSet([first]), targetTricks: 7);
    expect(result.status, ProofStatus.unknown);
    expect(result.nodes, 0);
  });

  test(
    'enumeration uses only exposed cards and public history; 20 legal worlds',
    () {
      final b = BeliefProvider.enumerate(fixture());
      expect(b.complete, isTrue);
      expect(b.worlds.length, 20);
      expect(b.assignmentsExamined, 20);
      final limited = BeliefProvider.enumerate(fixture(), worldBudget: 2);
      expect(limited.complete, isFalse);
      expect(limited.worlds.length, 2);
      final bounded = BeliefProvider.enumerate(fixture(), assignmentBudget: 1);
      expect(bounded.complete, isFalse);
      expect(bounded.assignmentsExamined, 1);
      expect(
        () => BeliefProvider.enumerate(
          TeachingPosition.fromFixture(
            deal: deal,
            contract: contract,
            history: [],
          ),
        ),
        throwsArgumentError,
      );
    },
  );
  test('world set rejects duplicate worlds and mismatched public history', () {
    final b = BeliefProvider.enumerate(fixture());
    expect(() => WorldSet([b.worlds[0], b.worlds[0]]), throwsArgumentError);
    expect(
      () => WorldSet([
        b.worlds[0],
        TeachingPosition.fromFixture(
          deal: deal,
          contract: contract,
          history: history.sublist(0, 39),
        ),
      ]),
      throwsArgumentError,
    );
  });
  test(
    'strategy fusion: common first card in each perfect-information world, no joint policy',
    () {
      final b = BeliefProvider.enumerate(fixture());
      for (final w in b.worlds.take(2)) {
        final r = v.verify(WorldSet([w]), targetTricks: 7);
        expect(r.status, ProofStatus.provenWithinScope);
        expect(r.rootActions['CK'], ProofStatus.provenWithinScope);
        expect(r.policy, isNotEmpty);
      }
      final joint = v.verify(pair(b), targetTricks: 7);
      expect(joint.status, ProofStatus.refutedWithinScope);
      expect(joint.rootActions['CK'], ProofStatus.refutedWithinScope);
      expect(joint.policy, isEmpty);
      print('fusion: ${joint.nodes} nodes, 2 explicit worlds');
    },
  );
  test('bounded search returns UNKNOWN instead of false proof', () {
    final b = BeliefProvider.enumerate(fixture());
    final limited = v.verify(pair(b), targetTricks: 7, nodeBudget: 1);
    expect(limited.status, ProofStatus.unknown);
    expect(limited.nodes, 1);
    expect(limited.policy, isEmpty);
  });
  test(
    'single-dummy positive common policy and all candidate root statuses',
    () {
      final b = BeliefProvider.enumerate(fixture());
      final r = v.verify(pair(b), targetTricks: 6);
      expect(r.status, ProofStatus.provenWithinScope);
      expect(r.policy[''], isNotNull);
      expect(r.rootActions[r.policy['']], ProofStatus.provenWithinScope);
      expect(
        r.policy.keys.every(
          (k) => RegExp(r'^(?:/[SHDC][2-9TJQKA])*$').hasMatch(k),
        ),
        isTrue,
      );
      print('positive policy: ${r.policy.length} public decision nodes');
    },
  );
  test(
    'real DDS PIMC says CK=1 in two worlds but common policy fails',
    () async {
      final b = BeliefProvider.enumerate(fixture());
      final solver = OfflineDdsSolver(
        python: Platform.environment['COACH_PYTHON'] ?? 'python3',
        worker: File('tool/position_worker.py').absolute.path,
      );
      final pimc = await PimcUpperBound.estimate(
        pair(b),
        solver,
        targetTricks: 7,
      );
      expect(pimc, isNotNull);
      expect(pimc!.makeFractions['CK'], 1);
      expect(
        v.verify(pair(b), targetTricks: 7).status,
        ProofStatus.refutedWithinScope,
      );
    },
    skip: Platform.environment['COACH_DDS_REAL'] != '1',
  );
  test('failed DDS never returns partial PIMC estimate', () async {
    final b = BeliefProvider.enumerate(fixture());
    final result = await PimcUpperBound.estimate(
      pair(b),
      OfflineDdsSolver(python: '/nonexistent/coach-python', worker: 'unused'),
      targetTricks: 7,
    );
    expect(result, isNull);
  });
}
