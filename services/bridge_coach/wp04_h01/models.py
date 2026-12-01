"""Derive explicit isolated-suit hypotheses from the declaring hands only."""
from dataclasses import dataclass, asdict
from generator.templates import SUITS, RANKS, parse_pbn

VERSION = "h01-v1"


@dataclass(frozen=True, repr=False)
class SuitModel:
    north: str
    south: str
    missing: str
    lead: str
    target: int
    max_losses: int
    north_entries: int
    south_entries: int
    east_vacancies: int
    west_vacancies: int


@dataclass(frozen=True, repr=False)
class Comparison:
    technique: str
    suit: str
    factor: str
    baseline: SuitModel
    variant: SuitModel


def top_run(holding):
    return next((i for i,r in enumerate(RANKS) if r not in holding),13)


def hypotheses(candidate):
    """No defender holding, solver result or source commentary is used.

    Isolated model assumes the suit is untouched, South is on lead later,
    opening lead is outside this suit, and only that defender card is known.
    Entry counts are explicit conditional assumptions, not board-derived facts.
    Outside top runs are optimistic counts, ignoring entries/blockage/ruffs.
    """
    h = parse_pbn(candidate.pbn)
    n,s = h["N"],h["S"]
    lead_suit = candidate.opening_lead[0]
    if candidate.technique == "ENTRY_MANAGEMENT":
        for x in SUITS:
            if x == lead_suit or len(n[x]) not in (5,6) or len(s[x]) not in (2,3):
                continue
            holding = n[x]+s[x]
            if "A" not in n[x] or "K" in holding or len(holding)<7:
                continue
            outside_aces = [y for y in SUITS if y!=x and "A" in n[y]]
            # An identifiable outside ace, not already forced by opening lead.
            if len(outside_aces)!=1 or outside_aces[0]==lead_suit:
                continue
            if sum("A" in n[y] or "K" in n[y] for y in SUITS if y!=x)!=1:
                continue
            outside = sum(top_run(n[y]+s[y]) for y in SUITS if y!=x)
            target = candidate.level+6-outside
            if not 2<=target<=len(n[x])-1:
                continue
            missing="".join(r for r in RANKS if r not in holding)
            base=SuitModel(n[x],s[x],missing,"S",target,1,0,0,13,12)
            variant=SuitModel(n[x],s[x],missing,"S",target,1,1,0,13,12)
            yield Comparison(candidate.technique,x,"NORTH_EXTERNAL_ENTRY",base,variant)
    elif candidate.technique == "SAFETY_PLAY":
        x="S";holding=n[x]+s[x]
        if (lead_suit==x or sorted((len(n[x]),len(s[x])))!=[4,5]
            or "A" not in holding or "K" not in holding or "Q" in holding):
            return
        # Require one top trump in each hand and plausible outside entries.
        if not (("A" in n[x] and "K" in s[x]) or ("K" in n[x] and "A" in s[x])):
            return
        if not all(any("A" in hand[y] for y in "HDC") for hand in (n,s)):
            return
        missing="".join(r for r in RANKS if r not in holding)
        base=SuitModel(n[x],s[x],missing,"S",4,0,1,1,13,12)
        variant=SuitModel(n[x],s[x],missing,"S",4,1,1,1,13,12)
        yield Comparison(candidate.technique,x,"PERMITTED_SUIT_LOSS",base,variant)


def evaluate_pair(a,b):
    """Both exact within the same allocation model or UNKNOWN."""
    if a.get("status")!="EXACT_WITHIN_MODEL" or b.get("status")!="EXACT_WITHIN_MODEL":
        return "UNKNOWN"
    if a["total_weight"]!=b["total_weight"] or a["world_count"]!=b["world_count"]:
        return "UNKNOWN"
    if b["best_weight"]<a["best_weight"]:
        return "INCONSISTENT_MONOTONICITY"
    if b["best_weight"]>a["best_weight"]:
        if set(a["best_cards"])!=set(b["best_cards"]):
            return "VALUE_AND_FIRST_ACTION_SET_CHANGED"
        return "VALUE_CHANGED"
    if set(a["best_cards"])!=set(b["best_cards"]):
        return "FIRST_ACTION_SET_CHANGED"
    return "NO_MEASURED_DIFFERENCE"
