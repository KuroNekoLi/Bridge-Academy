// Private offline generator bridge. Bridge Core owns all deal/play rules.
import 'dart:convert';
import 'dart:io';

import '../../../packages/bridge_core/lib/src/model.dart';
import '../../../packages/bridge_core/lib/src/game.dart';

Map<String, Object?> run(Map<String, dynamic> request) {
  if (request['version'] != 1) throw const FormatException('version');
  if (request['op'] == 'sample') {
    final seeds = (request['seeds'] as List).cast<int>();
    if (seeds.isEmpty ||
        seeds.length > 1024 ||
        seeds.any((s) => s < 0 || s > 0x7fffffff)) {
      throw const FormatException('budget');
    }
    return {
      'ok': true,
      'deals': [for (final seed in seeds) Deal.shuffled(seed: seed).toPbn()],
    };
  }
  if (request['op'] != 'replay') throw const FormatException('op');
  final deal = Deal.fromPbn(request['pbn'] as String);
  final declarer = Seat.fromLetter(request['declarer'] as String);
  final level = request['level'] as int;
  final strain = Strain.values.singleWhere((s) => s.code == request['strain']);
  if (level < 1 || level > 7) throw const FormatException('level');
  final contract = Contract(level: level, strain: strain, declarer: declarer);
  var state = GameState.justDeclareStart(
    deal,
    Seat.north,
    Vulnerability.none,
    contract,
  );
  final history = (request['history'] as List).cast<String>();
  if (history.isEmpty || history.length > 52)
    throw const FormatException('history');
  for (final code in history) {
    if (state.isFinished || code.length != 2)
      throw const FormatException('card');
    final card = Card(
      Suit.values.singleWhere((s) => s.pbn == code[0]),
      Rank.fromSymbol(code[1]),
    );
    state = BridgeGame.apply(
      state,
      CardAction(state.actorToPlay!, state.turn!, card),
    );
  }
  return {
    'ok': true,
    'events': state.version,
    'finished': state.isFinished,
    'dummy_exposed': state.dummyExposed,
    'declarer_tricks': state.tricks
        .where((t) => t.winner.isNS == declarer.isNS)
        .length,
  };
}

Future<void> main() async {
  try {
    final input = await stdin.transform(utf8.decoder).join();
    if (input.length > 131072) throw const FormatException('size');
    final request = jsonDecode(input) as Map<String, dynamic>;
    stdout.write(jsonEncode(run(request)));
  } catch (_) {
    // No request, PBN, card code, stacktrace or hidden data in errors.
    stderr.writeln('GENERATOR_CORE_REJECTED');
    exitCode = 2;
  }
}
