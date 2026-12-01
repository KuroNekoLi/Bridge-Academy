"""Offline CLI. Public stdout contains aggregate data only."""
import argparse
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import platform
from .core import CoreOracle, TOOL
from .identity import Dedup
from .corpus_index import screen_corpus
from .pipeline import Candidate, generate, validate
from .templates import TEMPLATES

ROOT = TOOL.parents[3]


def fingerprint(dart):
    h = hashlib.sha256()
    for path in sorted((ROOT / "packages/bridge_core/lib").rglob("*.dart")) + [TOOL]:
        h.update(str(path.relative_to(ROOT)).encode() + b"\0" + path.read_bytes() + b"\0")
    ver = subprocess.run([dart, "--version"], capture_output=True, text=True,
                         timeout=10, check=True)
    h.update((ver.stdout + ver.stderr).strip().encode())
    return h.hexdigest()


def generator_fingerprint():
    h = hashlib.sha256()
    for path in sorted(Path(__file__).resolve().parent.glob("*.py")):
        h.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return h.hexdigest()


def private_write(path, value):
    p = Path(path).expanduser().resolve()
    # Deliberately forbid outputs under the source checkout.
    if p == ROOT or ROOT in p.parents:
        raise ValueError("PRIVATE_OUTPUT_INSIDE_REPOSITORY")
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".wp04-private-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            json.dump(value, out, ensure_ascii=False, sort_keys=True, indent=2)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
        # Atomic no-overwrite publication on the same local filesystem.
        os.link(tmp, p)
    finally:
        os.unlink(tmp)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dart", default="dart")
    sub = parser.add_subparsers(dest="op", required=True)
    gen = sub.add_parser("generate", help="create unverified private candidates")
    gen.add_argument("--technique", choices=sorted(TEMPLATES), required=True)
    gen.add_argument("--private-out")
    bench = sub.add_parser("benchmark", help="benchmark structural candidates only")
    bench.add_argument("--private-out")
    for p in (gen, bench):
        p.add_argument("--exclude-corpus")
        p.add_argument("--corpus-sha256")
        p.add_argument("--count", type=int, default=3)
        p.add_argument("--seed", type=int, default=42)
        p.add_argument("--attempts", type=int, default=20000)
        p.add_argument("--budget-seconds", type=float, default=60)
    verify = sub.add_parser("verify", help="revalidate private candidate structure")
    verify.add_argument("--private-file", required=True)
    verify.add_argument("--puzzle", required=True)
    verify.add_argument("--budget-seconds", type=float, default=15)
    args = parser.parse_args(argv)
    try:
        core = CoreOracle(args.dart)
        rev = fingerprint(args.dart)
        generator_rev = generator_fingerprint()
        if args.op == "verify":
            if not 0 < args.budget_seconds <= 3600:
                raise ValueError("INVALID_BUDGET")
            payload = json.loads(Path(args.private_file).read_text())
            if payload.get("schema_version") != 1 or payload.get("generator_revision") != generator_rev:
                raise ValueError("GENERATOR_REVISION_MISMATCH")
            row = next(x for x in payload["candidates"] if x["id"] == args.puzzle)
            c = Candidate(**{k: row[k] for k in Candidate.__dataclass_fields__})
            if c.id != args.puzzle or c.core_revision != rev:
                raise ValueError("CANDIDATE_ID_OR_REVISION_MISMATCH")
            v = validate(c, core, args.budget_seconds)
            print(json.dumps({"status":v.status,"evidence":[asdict(e) for e in v.evidence],
                              "publish_eligible":False},sort_keys=True))
            return 0 if any(e.stage=="CORE" and e.status=="PASS" for e in v.evidence) else 2
        if bool(args.exclude_corpus) != bool(args.corpus_sha256):
            raise ValueError("CORPUS_PATH_AND_HASH_REQUIRED")
        index, corpus = (screen_corpus(args.exclude_corpus, args.corpus_sha256)
                         if args.exclude_corpus else (Dedup(), None))
        results, records = [], []
        techniques = [args.technique] if args.op == "generate" else sorted(TEMPLATES)
        for technique in techniques:
            candidates, report = generate(core, technique, args.count, args.seed,
                                          args.attempts, args.budget_seconds, rev, index)
            results.append(report)
            records.extend({**c.private_record(), "evidence": [asdict(e) for e in v.evidence]}
                           for c,v in candidates)
        if args.private_out:
            private_write(args.private_out, {"schema_version":1, "generator_revision":generator_rev,
                                            "corpus_screen":corpus,"candidates":records})
        print(json.dumps({"scope":"STRUCTURAL_CANDIDATES_ONLY",
                          "python":platform.python_version(),
                          "platform":platform.system()+" "+platform.machine(),
                          "generator_revision":generator_rev,"corpus_screen":corpus,
                          "reports":results,"strategy_certified":0,"publish_eligible":0},
                         sort_keys=True))
        return 0 if all(r["structural_candidates"]==args.count for r in results) else 3
    except Exception:
        # No private record, path, PBN or exception details in diagnostics.
        print("GENERATOR_REQUEST_FAILED", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
