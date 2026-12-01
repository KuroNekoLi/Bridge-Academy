// Private offline WP04 adapter. Calls WP03's existing solver; no live API.
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:bridge_core/bridge_core.dart';
import 'package:bridge_coach_solver/bridge_coach_solver.dart';

const ranks = 'AKQJT98765432';
const suitOrder = [Suit.spades, Suit.hearts, Suit.diamonds, Suit.clubs];

Card card(String code) {
  if (code.length != 2) throw const FormatException('card');
  return Card(
    Suit.values.singleWhere((s) => s.pbn == code[0]),
    Rank.fromSymbol(code[1]),
  );
}

Contract contract(Map<String, dynamic> request) {
  final label = request['contract'] as String;
  final level = int.parse(label[0]);
  if (level < 1 || level > 7) throw const FormatException('level');
  return Contract(
    level: level,
    strain: Strain.values.singleWhere((s) => s.code == label.substring(1)),
    declarer: Seat.fromLetter(request['declarer'] as String),
  );
}

Set<Card> parseHand(String text) {
  final groups = text.split('.');
  if (groups.length != 4) throw const FormatException('hand');
  final list = [
    for (var i = 0; i < 4; i++)
      for (final rank in groups[i].split(''))
        Card(suitOrder[i], Rank.fromSymbol(rank)),
  ];
  if (list.length != 13 || list.toSet().length != 13) {
    throw const FormatException('hand size');
  }
  return list.toSet();
}

// Build one legal seed world from ONLY public information. The actual
// hidden holdings of the candidate are not supplied in this request.
// WP03 BeliefProvider enumerates its own compatible worlds via Core.
TeachingPosition publicFixture(Map<String, dynamic> r, Contract c) {
  if (r.containsKey('full_world_pbn') ||
      r.containsKey('candidate_id') ||
      r.containsKey('seed') ||
      r['auction'] != null) {
    throw const FormatException('private fields');
  }
  final history = (r['public_history'] as List).cast<String>();
  if (history.length != 1) throw const FormatException('opening lead only');
  final hands = <Seat, Set<Card>>{};
  for (final pair in r['known_hands'] as List) {
    if (pair is! List || pair.length != 2) throw const FormatException('pair');
    final owner = Seat.fromLetter(pair[0] as String);
    if (hands.containsKey(owner))
      throw const FormatException('duplicate owner');
    hands[owner] = parseHand(pair[1] as String);
  }
  if (hands.length != 2 ||
      !hands.containsKey(c.declarer) ||
      !hands.containsKey(c.dummy)) {
    throw const FormatException('visible seats');
  }
  final lead = card(history.single);
  final known = {...hands[c.declarer]!, ...hands[c.dummy]!, lead};
  if (known.length != 27) throw const FormatException('duplicate known card');
  final unknown = [
    for (final suit in Suit.values)
      for (final rank in Rank.values)
        if (!known.contains(Card(suit, rank))) Card(suit, rank),
  ];
  if (unknown.length != 25) throw const FormatException('unknown cards');
  hands[c.openingLeader] = {lead, ...unknown.take(12)};
  hands[c.openingLeader.partner] = unknown.skip(12).toSet();
  return TeachingPosition.fromFixture(
    deal: Deal(hands),
    contract: c,
    history: [lead],
  );
}

Future<Map<String, Object?>> evaluate(
  String op,
  Map<String, dynamic> r,
  String python,
  String worker,
  Duration remaining,
) async {
  if (r['schema_version'] != 1 ||
      r['scope'] != 'OFFLINE_SYNTHETIC_TRAINING_ONLY') {
    throw const FormatException('scope');
  }
  final c = contract(r);
  if (op == 'dds') {
    final history = (r['public_history'] as List).cast<String>();
    if (history.length != 1) throw const FormatException('opening lead only');
    final fixture = TeachingPosition.fromFixture(
      deal: Deal.fromPbn(r['full_world_pbn'] as String),
      contract: c,
      history: history.map(card).toList(),
    );
    final result = await OfflineDdsSolver(
      python: python,
      worker: worker,
      timeout: Duration(milliseconds: min(10000, remaining.inMilliseconds)),
    ).solve(fixture);
    if (result.status != SolveStatus.doubleDummy) {
      return {
        'status': 'UNKNOWN',
        'reason':
            [
              'WORKER_FAILURE',
              'TIMEOUT',
              'WORKER_OR_PROTOCOL_FAILURE',
            ].contains(result.reason)
            ? result.reason!
            : 'WP03_DDS_UNKNOWN',
      };
    }
    return {
      'status': 'DOUBLE_DUMMY_ONLY',
      'max_declarer_tricks': result.declarerTotalTricks.values.reduce(max),
      'legal_actions': result.declarerTotalTricks.length,
      'engine_version': result.engineVersion,
      'binary_sha256': result.binarySha256,
      'scope': 'FIXED_WORLD_AFTER_SPECIFIED_LEAD',
    };
  }
  if (op == 'sd') {
    final position = publicFixture(r, c);
    final belief = BeliefProvider.enumerate(
      position,
      worldBudget: 8,
      assignmentBudget: 10000,
    );
    if (belief.worlds.isEmpty) {
      return {'status': 'UNKNOWN', 'reason': 'NO_COMPATIBLE_WORLD'};
    }
    final proof = FiniteWorldVerifier().verify(
      WorldSet(belief.worlds),
      targetTricks: c.targetTricks,
      nodeBudget: 100000,
      timeBudget: remaining,
    );
    // Full-game proof is not supported in the current WP03 checkpoint.
    // Do not pass a proof/certification even if this limit changes later.
    return {
      'status': 'UNKNOWN',
      'reason': 'FULL_GAME_COMMON_POLICY_NOT_CERTIFIED',
      'wp03_status': proof.status.name,
      'world_count': belief.worlds.length,
      'coverage_complete': belief.complete,
      'assignments_examined': belief.assignmentsExamined,
      'nodes': proof.nodes,
      'scope': 'DETERMINISTIC_BOUNDED_WORLD_PREFIX_NOT_PROBABILITY',
    };
  }
  throw const FormatException('op');
}

Future<void> main(List<String> args) async {
  try {
    if (args.length != 2) throw const FormatException('arguments');
    // Reading the async stdin stream to EOF can close the descriptor before
    // WP03 starts its nested worker on macOS. Use the private line protocol.
    final input = stdin.readLineSync(encoding: utf8) ?? '';
    if (input.length > 262144) throw const FormatException('size');
    final request = jsonDecode(input) as Map<String, dynamic>;
    final op = request['op'] as String;
    final budget = request['budget_ms'] as int;
    final entries = (request['requests'] as List).cast<Map<String, dynamic>>();
    if (request['version'] != 1 ||
        !['dds', 'sd'].contains(op) ||
        budget < 1 ||
        budget > 300000 ||
        entries.isEmpty ||
        entries.length > 128) {
      throw const FormatException('batch');
    }
    final watch = Stopwatch()..start();
    final results = <Map<String, Object?>>[];
    for (final r in entries) {
      final remaining = Duration(milliseconds: budget) - watch.elapsed;
      if (remaining.inMilliseconds <= 0) {
        results.add({'status': 'UNKNOWN', 'reason': 'BATCH_TIMEOUT'});
        continue;
      }
      try {
        results.add(await evaluate(op, r, args[0], args[1], remaining));
      } catch (_) {
        results.add({'status': 'UNKNOWN', 'reason': 'WP03_FIXTURE_REJECTED'});
      }
    }
    stdout.write(jsonEncode({'version': 1, 'results': results}));
  } catch (_) {
    stderr.writeln('GENERATOR_WP03_FAILURE');
    exitCode = 2;
  }
}
