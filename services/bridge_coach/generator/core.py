"""Private stdin protocol to existing Dart Bridge Core."""
from pathlib import Path
import json
import subprocess

TOOL = Path(__file__).resolve().parents[1] / "tool" / "generator_core.dart"


class CoreUnavailable(RuntimeError):
    pass


class CoreRejected(ValueError):
    pass


class CoreOracle:
    def __init__(self, dart="dart"):
        self.dart = dart

    def call(self, op, timeout, **fields):
        if timeout <= 0:
            raise CoreUnavailable("CORE_BUDGET_EXHAUSTED")
        try:
            result = subprocess.run(
                [self.dart, str(TOOL)],
                input=json.dumps({"version": 1, "op": op, **fields}),
                capture_output=True, text=True, timeout=timeout,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            raise CoreUnavailable("CORE_UNAVAILABLE_OR_TIMEOUT") from None
        if result.returncode:
            if result.stderr.strip() == "GENERATOR_CORE_REJECTED":
                raise CoreRejected("CORE_REJECTED")
            raise CoreUnavailable("CORE_PROCESS_FAILED")
        try:
            output = json.loads(result.stdout)
        except (TypeError, ValueError):
            raise CoreUnavailable("CORE_RESPONSE_INVALID") from None
        if not isinstance(output, dict) or output.get("ok") is not True:
            raise CoreUnavailable("CORE_RESPONSE_INVALID")
        return output

    def sample(self, seeds, timeout):
        result = self.call("sample", timeout, seeds=list(seeds))
        deals = result.get("deals")
        if not isinstance(deals, list) or len(deals) != len(seeds) or not all(isinstance(x, str) for x in deals):
            raise CoreUnavailable("CORE_SAMPLE_INVALID")
        return deals

    def replay(self, candidate, history, timeout):
        return self.call("replay", timeout, pbn=candidate.pbn,
                         declarer=candidate.declarer, level=candidate.level,
                         strain=candidate.strain, history=list(history))
