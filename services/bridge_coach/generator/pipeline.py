"""Generate reproducible PRIVATE candidates. All publication remains blocked."""
from dataclasses import dataclass, asdict, field
from collections import Counter
import hashlib
import time
import math
import statistics
from .core import CoreUnavailable, CoreRejected
from .identity import canonical, Dedup, digest
from .templates import parse_pbn, TEMPLATES, VERSION, RANKS, SEATS
from .solver_port import advisory


@dataclass(frozen=True, repr=False)
class Candidate:
    pbn: str
    technique: str
    level: int
    strain: str
    opening_lead: str
    seed: int
    attempt: int
    core_seed: int
    core_revision: str
    declarer: str = "S"
    template_version: str = VERSION
    parent_id: str | None = None
    mutation: str | None = None

    @property
    def id(self):
        return digest([self.level, canonical(self.pbn, self.declarer, self.strain, self.opening_lead)])

    @property
    def family(self):
        return canonical(self.pbn, self.declarer)

    @property
    def near(self):
        return canonical(self.pbn, self.declarer, coarse=True)

    def private_record(self):
        return {**asdict(self), "id": self.id, "family": self.family, "near": self.near,
                "source": "INDEPENDENT_SYNTHETIC_CANDIDATE",
                "technique_status": "HYPOTHESIS", "objective": "MAKE_CONTRACT",
                "publication_status": "BLOCKED", "training_eligible": False}


@dataclass(frozen=True)
class Evidence:
    stage: str
    status: str
    reason: str


@dataclass
class Validation:
    evidence: list[Evidence] = field(default_factory=list)
    # Not a publish-capable API until authenticated WP03 proof/replay
    # contracts and all other release gates exist.
    publish_eligible: bool = field(default=False, init=False)

    @property
    def status(self):
        if any(x.status == "REJECTED" for x in self.evidence):
            return "REJECTED"
        return "UNVERIFIED_CANDIDATE"


def validate(candidate, core, timeout, solver=None):
    result = Validation()
    try:
        template = TEMPLATES.get(candidate.technique)
        if (template is None or candidate.level != template.level
            or candidate.strain != template.strain or candidate.declarer != "S"
            or candidate.template_version != VERSION
            or not template.match(parse_pbn(candidate.pbn))):
            result.evidence.append(Evidence("TEMPLATE", "REJECTED", "STRUCTURAL_CONSTRAINT_MISMATCH"))
            return result
    except (ValueError, TypeError, KeyError):
        result.evidence.append(Evidence("TEMPLATE", "REJECTED", "INVALID_CANDIDATE"))
        return result
    start = time.monotonic()
    try:
        replay = core.replay(candidate, [candidate.opening_lead], timeout)
        if (replay.get("events") != 1 or replay.get("dummy_exposed") is not True
            or replay.get("finished") is not False):
            raise CoreUnavailable("CORE_REPLAY_INVALID")
        result.evidence.append(Evidence("CORE", "PASS", "LEGAL_DEAL_AND_OPENING_LEAD"))
    except CoreRejected:
        result.evidence.append(Evidence("CORE", "REJECTED", "ILLEGAL_DEAL_OR_LEAD"))
        return result
    except CoreUnavailable:
        result.evidence.append(Evidence("CORE", "UNKNOWN", "CORE_UNAVAILABLE_OR_TIMEOUT"))
        return result
    for stage, reason in advisory(candidate, solver, max(0, timeout-(time.monotonic()-start))).items():
        result.evidence.append(Evidence(stage, "UNKNOWN", reason))
    for stage in ("COUNTEREXAMPLE_REPLAY",
                  "ALTERNATIVE_SOLUTIONS", "TECHNIQUE_NECESSITY", "DIFFICULTY",
                  "CORPUS_NOVELTY", "RIGHTS_REVIEW"):
        result.evidence.append(Evidence(stage, "UNKNOWN", "NOT_VERIFIED"))
    return result


def seed_for(seed, attempt):
    return int.from_bytes(hashlib.sha256(f"wp04-v1:{seed}:{attempt}".encode()).digest()[:4], "big") & 0x7fffffff


def generate(core, technique, count, seed, attempts, seconds, core_revision, dedup=None):
    if (technique not in TEMPLATES or type(count) is not int or not 1 <= count <= 1000
        or type(attempts) is not int or not 1 <= attempts <= 1_000_000
        or type(seed) is not int or not isinstance(seconds, (int,float))
        or not 0 < seconds <= 3600 or not core_revision):
        raise ValueError("INVALID_GENERATION_REQUEST")
    t = TEMPLATES[technique]
    index = dedup if dedup is not None else Dedup()
    start = time.monotonic()
    deadline = start + seconds
    accepted, reports = [], Counter()
    latencies = []
    previous_accept = start
    used = sampled = 0
    stop = "ATTEMPT_BUDGET"
    while used < attempts and len(accepted) < count:
        if time.monotonic() >= deadline:
            stop = "TIME_BUDGET"
            break
        size = min(256, attempts - used)
        seeds = [seed_for(seed, i) for i in range(used, used+size)]
        try:
            deals = core.sample(seeds, deadline-time.monotonic())
        except CoreUnavailable:
            stop = "CORE_UNAVAILABLE_OR_TIMEOUT"
            break
        sampled += size
        for pbn, cs in zip(deals, seeds):
            if time.monotonic() >= deadline:
                stop = "TIME_BUDGET"
                break
            attempt = used
            used += 1
            opening = t.match(parse_pbn(pbn))
            if not opening:
                reports["STRUCTURAL_CONSTRAINT_MISS"] += 1
                continue
            c = Candidate(pbn, t.id, t.level, t.strain, opening, seed,
                          attempt, cs, core_revision)
            reason = index.reason(c)
            if reason:
                reports[reason] += 1
                continue
            v = validate(c, core, deadline-time.monotonic())
            if not any(e.stage == "CORE" and e.status == "PASS" for e in v.evidence):
                reports["CORE_REJECTED_OR_UNKNOWN"] += 1
                if v.status != "REJECTED":
                    stop = "CORE_UNAVAILABLE_OR_TIMEOUT"
                    break
                continue
            index.add(c)
            accepted.append((c, v))
            now = time.monotonic()
            latencies.append(now-previous_accept)
            previous_accept = now
            if len(accepted) == count:
                stop = "TARGET_REACHED"
                break
        if stop in ("TIME_BUDGET", "CORE_UNAVAILABLE_OR_TIMEOUT"):
            break
    report = {"technique": technique, "requested_candidates": count,
              "structural_candidates": len(accepted), "attempts_examined": used,
              "deals_sampled": sampled, "rejections": dict(reports), "stop": stop,
              "core_revision": core_revision, "template_version": VERSION,
              "strategy_certified": 0, "publish_eligible": 0,
              "elapsed_seconds": round(time.monotonic()-start, 6),
              "candidate_interval_p50_seconds": round(statistics.median(latencies),6) if latencies else None,
              "candidate_interval_p95_seconds": round(sorted(latencies)[math.ceil(.95*len(latencies))-1],6) if latencies else None}
    assert used == len(accepted) + sum(reports.values())
    return accepted, report


def contrastive(parent, seat_a, seat_b, suit, rank_a, rank_b, core, timeout):
    """Swap two same-suit cards; retain lineage; never claim strategy changed."""
    h = parse_pbn(parent.pbn)
    if (seat_a not in tuple(SEATS) or seat_b not in tuple(SEATS) or seat_a == seat_b
        or suit not in tuple("SHDC") or rank_a not in tuple(RANKS) or rank_b not in tuple(RANKS) or rank_a == rank_b or
        rank_a not in h[seat_a][suit] or rank_b not in h[seat_b][suit]):
        raise ValueError("INVALID_SWAP")
    h[seat_a][suit] = h[seat_a][suit].replace(rank_a, rank_b)
    h[seat_b][suit] = h[seat_b][suit].replace(rank_b, rank_a)
    pbn = "N:" + " ".join(".".join("".join(r for r in RANKS if r in h[seat][x])
                                    for x in "SHDC") for seat in SEATS)
    template = TEMPLATES[parent.technique]
    opening = template.match(h)
    # Preserve the original lead and contract; otherwise the change is confounded.
    if not opening or parent.opening_lead[1] not in h["W"][parent.opening_lead[0]]:
        raise ValueError("SWAP_BREAKS_TEMPLATE_OR_LEAD")
    child = Candidate(pbn, parent.technique, parent.level, parent.strain,
                      parent.opening_lead, parent.seed, parent.attempt,
                      parent.core_seed, parent.core_revision, parent.declarer,
                      parent.template_version, parent.id,
                      f"{seat_a}:{suit}{rank_a}<->{seat_b}:{suit}{rank_b}")
    if child.id == parent.id:
        raise ValueError("IDENTITY_UNCHANGED")
    return child, validate(child, core, timeout)


def verify_witness(candidate, cards, expected, core, timeout):
    """Check one complete transcript, not a common information-set policy."""
    if (expected not in ("MADE", "DOWN") or not isinstance(cards, (list, tuple))
        or len(cards) != 52 or cards[0] != candidate.opening_lead):
        return Evidence("WITNESS", "REJECTED", "INVALID_COMPLETE_TRACE")
    try:
        r = core.replay(candidate, cards, timeout)
    except CoreRejected:
        return Evidence("WITNESS", "REJECTED", "ILLEGAL_TRACE")
    except CoreUnavailable:
        return Evidence("WITNESS", "UNKNOWN", "CORE_UNAVAILABLE_OR_TIMEOUT")
    tricks = r.get("declarer_tricks")
    if (r.get("finished") is not True or r.get("events") != 52
        or type(tricks) is not int or not 0 <= tricks <= 13):
        return Evidence("WITNESS", "UNKNOWN", "INVALID_TERMINAL_RESPONSE")
    actual = "MADE" if tricks >= candidate.level + 6 else "DOWN"
    if expected != actual:
        return Evidence("WITNESS", "REJECTED", "OUTCOME_MISMATCH")
    return Evidence("WITNESS", "PASS", "ONE_LEGAL_COMPLETE_TRACE_NOT_STRATEGY_PROOF")
