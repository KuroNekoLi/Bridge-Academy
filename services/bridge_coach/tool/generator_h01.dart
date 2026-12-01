// Private, rank-only isolated-suit research bridge to WP03-B.
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:bridge_core/bridge_core.dart';
import 'package:bridge_coach_solver/bridge_coach_solver.dart';

Map<String, Object?> solve(Map<String, dynamic> row, Duration remaining) {
  final p = SuitProblem(
    north: row['north'] as String,
    south: row['south'] as String,
    missing: row['missing'] as String,
    lead: Seat.fromLetter(row['lead'] as String),
    target: row['target'] as int,
    maxLosses: row['max_losses'] as int,
    northEntries: row['north_entries'] as int,
    southEntries: row['south_entries'] as int,
    eastVacancies: row['east_vacancies'] as int,
    westVacancies: row['west_vacancies'] as int,
  );
  final r = SuitCombinationSolver().solve(
    p,
    nodeBudget: 500000,
    frontierBudget: 256,
    memoPolicyBudget: 5000000,
    timeBudget: Duration(milliseconds: min(5000, remaining.inMilliseconds)),
  );
  if (r.status != SuitSolveStatus.exactWithinModel) {
    return {
      'status': 'UNKNOWN',
      'reason': r.reason,
      'world_count': r.worldCount,
      'nodes': r.nodes,
    };
  }
  final scores = r.actions;
  if (scores.isEmpty) throw const FormatException('empty exact result');
  return {
    'status': 'EXACT_WITHIN_MODEL',
    'world_count': r.worldCount,
    'nodes': r.nodes,
    'total_weight': scores.values.first.totalWeight,
    'best_weight': scores.values.map((v) => v.successWeight).reduce(max),
    'best_cards': r.bestCards,
    'actions': {for (final e in scores.entries) e.key: e.value.successWeight},
    'guarantees_target_in_model': r.guaranteesTarget,
  };
}

void main() {
  try {
    final line = stdin.readLineSync(encoding: utf8) ?? '';
    if (line.length > 262144) throw const FormatException('size');
    final data = jsonDecode(line) as Map<String, dynamic>;
    final rows = (data['models'] as List).cast<Map<String, dynamic>>();
    final budget = data['budget_ms'] as int;
    if (data['version'] != 1 ||
        rows.isEmpty ||
        rows.length > 256 ||
        budget < 1 ||
        budget > 300000)
      throw const FormatException('budget');
    final watch = Stopwatch()..start();
    final results = <Map<String, Object?>>[];
    for (final row in rows) {
      final remaining = Duration(milliseconds: budget) - watch.elapsed;
      if (remaining.inMilliseconds <= 0) {
        results.add({'status': 'UNKNOWN', 'reason': 'BATCH_TIMEOUT'});
      } else {
        try {
          results.add(solve(row, remaining));
        } catch (_) {
          results.add({'status': 'UNKNOWN', 'reason': 'MODEL_REJECTED'});
        }
      }
    }
    stdout.write(jsonEncode({'version': 1, 'results': results}));
  } catch (_) {
    stderr.writeln('H01_REQUEST_FAILED');
    exitCode = 2;
  }
}
