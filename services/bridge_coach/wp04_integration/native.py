"""Reuse the existing WP03 Dart API; never infer proof from DDS results."""
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
from generator.core import TOOL
from generator.solver_port import make_dds_request, make_sd_request, SolverReport

COACH = TOOL.parents[1]
SOLVER = COACH / "solver"
DART_TOOL = COACH / "tool" / "generator_wp03.dart"
PACKAGE_CONFIG = SOLVER / ".dart_tool" / "package_config.json"
WORKER = SOLVER / "tool" / "position_worker.py"


def implementation_fingerprint():
    h = hashlib.sha256()
    files = sorted((SOLVER / "lib").rglob("*.dart")) + [
        WORKER, SOLVER / "requirements-research.txt", DART_TOOL,
        Path(__file__).resolve(), Path(__file__).with_name("__main__.py"),
    ]
    for f in files:
        h.update(str(f.relative_to(COACH)).encode()+b"\0"+f.read_bytes()+b"\0")
    return h.hexdigest()


class NativeWp03:
    def __init__(self, python, dart="dart"):
        self.python = python
        self.dart = dart
        if not PACKAGE_CONFIG.is_file() or not WORKER.is_file():
            raise RuntimeError("WP03_DEPENDENCY_NOT_CONFIGURED")

    def batch(self, op, requests, timeout):
        if op not in ("dds", "sd") or not 1 <= len(requests) <= 128 or not 0 < timeout <= 300:
            raise ValueError("INVALID_WP03_BUDGET")
        failure = lambda reason: [dict(status="UNKNOWN",reason=reason) for _ in requests]
        # Own process group: a timed-out Dart process cannot leave its DDS
        # children running. POSIX/Mac research scope only.
        if os.name != "posix":
            return failure("UNSUPPORTED_PROCESS_ISOLATION")
        try:
            p = subprocess.Popen(
                [self.dart, f"--packages={PACKAGE_CONFIG}", str(DART_TOOL),
                 self.python, str(WORKER)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, start_new_session=True,
            )
        except OSError:
            return failure("WP03_PROCESS_UNAVAILABLE")
        try:
            stdout, _ = p.communicate(json.dumps({
                "version":1, "op":op, "budget_ms":max(1,int(timeout*1000)),
                "requests":[asdict(r) for r in requests],
            })+"\n", timeout=timeout+3)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.communicate()
            return failure("WP03_BATCH_TIMEOUT")
        if p.returncode != 0:
            return failure("WP03_PROCESS_FAILURE")
        try:
            data = json.loads(stdout)
            if data["version"] != 1 or len(data["results"]) != len(requests):
                raise ValueError
            validated=[]
            for result in data["results"]:
                if not isinstance(result,dict):
                    raise ValueError
                if result.get("status") == "UNKNOWN":
                    if op=="sd" and result.get("reason")=="FULL_GAME_COMMON_POLICY_NOT_CERTIFIED":
                        if (type(result.get("world_count")) is not int or not 1<=result["world_count"]<=8
                            or type(result.get("coverage_complete")) is not bool
                            or result.get("wp03_status")!="unknown"):
                            validated.append({"status":"UNKNOWN","reason":"WP03_PROOF_SCOPE_UNVERIFIED"})
                        else:
                            validated.append({k:result[k] for k in
                                ("status","reason","world_count","coverage_complete",
                                 "wp03_status","assignments_examined","nodes","scope")})
                    else:
                        validated.append({"status":"UNKNOWN","reason":result.get("reason") if result.get("reason") in {"WORKER_FAILURE","TIMEOUT","WORKER_OR_PROTOCOL_FAILURE","BATCH_TIMEOUT","WP03_FIXTURE_REJECTED","NO_COMPATIBLE_WORLD","WP03_DDS_UNKNOWN"} else "WP03_UNKNOWN"})
                    continue
                if op!="dds" or result.get("status")!="DOUBLE_DUMMY_ONLY":
                    raise ValueError
                if (type(result.get("max_declarer_tricks")) is not int
                    or not 0<=result["max_declarer_tricks"]<=13
                    or type(result.get("legal_actions")) is not int
                    or not 1<=result["legal_actions"]<=13
                    or result.get("engine_version")!="2.9.0"
                    or result.get("scope")!="FIXED_WORLD_AFTER_SPECIFIED_LEAD"
                    or len(result.get("binary_sha256",""))!=64
                    or any(c not in "0123456789abcdef" for c in result["binary_sha256"])):
                    raise ValueError
                validated.append({k:result[k] for k in (
                    "status","max_declarer_tricks","legal_actions",
                    "engine_version","binary_sha256","scope")})
            return validated
        except (ValueError, TypeError, KeyError):
            return failure("WP03_RESPONSE_INVALID")

    # Implements the preliminary generator SolverPort; even real outputs
    # remain advisory there. Full details used by the explicit screening CLI.
    def evaluate_dds(self, request, timeout):
        r=self.batch("dds",[request],timeout)[0]
        return SolverReport(request.candidate_id,r.get("engine_version","UNKNOWN"),
                            r["status"],1,r["status"]=="DOUBLE_DUMMY_ONLY")

    def evaluate_single_dummy(self, request, timeout):
        r=self.batch("sd",[request],timeout)[0]
        return SolverReport(request.observation_id,"WP03_BOUNDED",r["status"],
                            r.get("world_count",0),False)
