/// Private offline research API. Never wire into a live game or PlayerView.
library;

import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:bridge_core/bridge_core.dart';
import 'package:crypto/crypto.dart';

part 'src/finite_world.dart';
part 'src/advanced_single_dummy.dart';
part 'src/conditional_belief.dart';
part 'src/suit_combination.dart';

/// An explicit, independently authorized teaching fixture, replayed by Core.
/// Not constructible from a live GameState, archive token, or client request.
final class TeachingPosition {
  TeachingPosition._(this._state);
  final GameState _state;

  factory TeachingPosition.fromFixture({
    required Deal deal,
    required Contract contract,
    required List<Card> history,
  }) {
    var state = GameState.justDeclareStart(
      deal,
      contract.declarer,
      Vulnerability.none,
      contract,
    );
    for (final card in history) {
      if (state.isFinished) throw ArgumentError('History exceeds board');
      state = BridgeGame.apply(
        state,
        CardAction(state.actorToPlay!, state.turn!, card),
      );
    }
    if (state.isFinished) throw ArgumentError('Terminal position');
    return TeachingPosition._(state);
  }

  Map<String, Object> _request() {
    final s = _state;
    final contract = s.contract!;
    final leader = s.currentTrick.isEmpty
        ? s.turn!
        : s.currentTrick.first.handOwner;
    return {
      'schemaVersion': 1,
      'scope': 'OFFLINE_TEACHING_FIXTURE',
      'hands': {
        for (final seat in Seat.values)
          seat.letter: s.hands[seat]!.map((c) => c.code).toList()..sort(),
      },
      'trump': contract.strain.code,
      'first': leader.letter,
      'turn': s.turn!.letter,
      'declarer': contract.declarer.letter,
      'completed': s.tricks.length,
      'won': s.tricks
          .where((t) => t.winner.isNS == contract.declarer.isNS)
          .length,
      'currentTrick': s.currentTrick.map((p) => p.card.code).toList(),
      'legal': s.legalCards(s.turn!).map((c) => c.code).toList()..sort(),
    };
  }
}

enum SolveStatus { doubleDummy, unknown }

final class PositionResult {
  const PositionResult.unknown(this.reason)
    : status = SolveStatus.unknown,
      declarerTotalTricks = const {},
      engineVersion = null,
      binarySha256 = null;
  PositionResult._(
    Map<String, int> values,
    this.engineVersion,
    this.binarySha256,
  ) : status = SolveStatus.doubleDummy,
      reason = null,
      declarerTotalTricks = Map.unmodifiable(values);
  final SolveStatus status;
  final String? reason;
  final Map<String, int> declarerTotalTricks;
  final String? engineVersion;
  final String? binarySha256;
}

final class OfflineDdsSolver {
  OfflineDdsSolver({
    required this.python,
    required this.worker,
    this.timeout = const Duration(seconds: 10),
  }) {
    if (timeout <= Duration.zero) throw ArgumentError('Invalid timeout');
  }
  final String python;
  final String worker;
  final Duration timeout;

  Future<PositionResult> solve(TeachingPosition position) async {
    Process? process;
    try {
      final request = position._request();
      process = await Process.start(python, [worker]);
      final p = process;
      // Bounded stdout; discard private stderr. Await both streams to avoid deadlock.
      final output = <int>[];
      final outDone = p.stdout.forEach((bytes) {
        if (output.length + bytes.length > 8192) {
          p.kill(ProcessSignal.sigkill);
          throw const FormatException('Invalid worker output');
        }
        output.addAll(bytes);
      });
      final errDone = p.stderr.drain<void>();
      p.stdin.write(jsonEncode(request));
      await p.stdin.close();
      final code = await Future.wait<Object?>([
        p.exitCode,
        outDone,
        errDone,
      ]).timeout(timeout);
      if (code.first != 0)
        return const PositionResult.unknown('WORKER_FAILURE');
      return _decode(utf8.decode(output), request);
    } on TimeoutException {
      process?.kill(ProcessSignal.sigkill);
      return const PositionResult.unknown('TIMEOUT');
    } catch (_) {
      process?.kill(ProcessSignal.sigkill);
      return const PositionResult.unknown('WORKER_OR_PROTOCOL_FAILURE');
    }
  }

  PositionResult _decode(String response, Map<String, Object> request) {
    final data = jsonDecode(response);
    if (data is! Map<String, dynamic> ||
        data.length != 6 ||
        data['schemaVersion'] != 1 ||
        data['scope'] != 'DOUBLE_DUMMY_ONLY' ||
        data['endplayVersion'] != '0.5.12' ||
        data['ddsVersion'] != '2.9.0' ||
        data['binarySha256'] is! String ||
        !RegExp(r'^[a-f0-9]{64}$').hasMatch(data['binarySha256'] as String)) {
      throw const FormatException('Invalid worker metadata');
    }
    final raw = data['declarerTotalTricks'];
    final legal = (request['legal'] as List<String>).toSet();
    final won = request['won'] as int;
    final max = won + 13 - (request['completed'] as int);
    if (raw is! Map<String, dynamic> ||
        raw.length != legal.length ||
        !raw.keys.every(legal.contains) ||
        raw.values.any((v) => v is! int || v < won || v > max)) {
      throw const FormatException('Invalid worker values');
    }
    return PositionResult._(
      raw.cast<String, int>(),
      data['ddsVersion'] as String,
      data['binarySha256'] as String,
    );
  }
}
