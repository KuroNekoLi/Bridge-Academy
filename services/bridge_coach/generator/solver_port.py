"""WP03 integration boundary; no invented engine or trusted proof ingestion."""
from dataclasses import dataclass
from typing import Protocol
from time import monotonic
from .identity import digest
from .templates import parse_pbn, SUITS, SEATS


@dataclass(frozen=True, repr=False)
class DDSRequest:
    schema_version: int
    candidate_id: str
    full_world_pbn: str
    declarer: str
    contract: str
    public_history: tuple[str, ...]
    scope: str = "OFFLINE_SYNTHETIC_TRAINING_ONLY"


@dataclass(frozen=True, repr=False)
class SingleDummyRequest:
    schema_version: int
    observation_id: str
    declarer: str
    contract: str
    known_hands: tuple[tuple[str, str], ...]
    public_history: tuple[str, ...]
    objective: str = "MAKE_CONTRACT"
    auction: None = None
    vulnerability: str = "none"
    scope: str = "OFFLINE_SYNTHETIC_TRAINING_ONLY"


@dataclass(frozen=True)
class SolverReport:
    request_id: str
    engine_version: str
    status: str
    world_count: int
    exact: bool
    proof_hash: str | None = None


class SolverPort(Protocol):
    def evaluate_dds(self, request: DDSRequest, timeout: float) -> SolverReport: ...
    def evaluate_single_dummy(self, request: SingleDummyRequest, timeout: float) -> SolverReport: ...


def make_dds_request(candidate):
    return DDSRequest(1, candidate.id, candidate.pbn, candidate.declarer,
                      f"{candidate.level}{candidate.strain}", (candidate.opening_lead,))


def make_sd_request(candidate):
    h = parse_pbn(candidate.pbn)
    dummy = SEATS[(SEATS.index(candidate.declarer)+2)%4]
    hands = tuple((seat, ".".join(h[seat][s] for s in SUITS))
                  for seat in (candidate.declarer, dummy))
    contract = f"{candidate.level}{candidate.strain}"
    history = (candidate.opening_lead,)
    key = digest([1, candidate.declarer, contract, hands, history, "none", None])
    # No private PBN, RNG seed, candidate ID, or opponent holding in SD request.
    return SingleDummyRequest(1, key, candidate.declarer, contract, hands, history)


def advisory(candidate, solver: SolverPort | None, timeout):
    """Port responses never confer certification or publication permission.
    WP03's actual proof, scope and replay formats still need integration.
    Adapter must enforce the provided timeout; do not attach an untrusted
    or remote implementation. This port is not a public endpoint.
    """
    stages = ("DDS", "SINGLE_DUMMY")
    if solver is None:
        return dict.fromkeys(stages, "WP03_ADAPTER_NOT_CONFIGURED")
    deadline = monotonic() + timeout
    out = {}
    for stage in stages:
        remaining = deadline-monotonic()
        if remaining <= 0:
            out[stage] = "SOLVER_BUDGET_EXHAUSTED"
            continue
        try:
            if stage == "DDS":
                request = make_dds_request(candidate)
                report = solver.evaluate_dds(request, remaining)
                expected = request.candidate_id
            else:
                request = make_sd_request(candidate)
                report = solver.evaluate_single_dummy(request, remaining)
                expected = request.observation_id
            if (not isinstance(report, SolverReport) or report.request_id != expected
                or not report.engine_version or type(report.world_count) is not int
                or report.world_count < 1 or type(report.exact) is not bool):
                out[stage] = "SOLVER_REPORT_INVALID"
            else:
                out[stage] = "SOLVER_REPORT_UNVERIFIED"
        except Exception:
            out[stage] = "SOLVER_FAILURE_OR_TIMEOUT"
    return out
