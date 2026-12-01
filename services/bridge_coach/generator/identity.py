"""Conservative fingerprints; canonical across rotation and suit relabeling."""
from itertools import permutations
import hashlib
import json
from .templates import SEATS, SUITS, parse_pbn


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def canonical(pbn, declarer, strain=None, opening_lead=None, coarse=False):
    h = parse_pbn(pbn)
    start = SEATS.index(declarer)
    rotations = [SEATS[start:] + SEATS[:start]] if strain is not None else [SEATS[i:] + SEATS[:i] for i in range(4)]
    forms = []
    for rotated in rotations:
        if strain is None:
            # Sorting suit columns gives the minimum row-major tuple over all
            # suit permutations. For a family no trump/lead metadata is used.
            columns = sorted(tuple(
                (len(h[seat][x]), "".join(r for r in h[seat][x] if r in "AKQJT"))
                if coarse else h[seat][x] for seat in rotated
            ) for x in SUITS)
            forms.append((tuple(zip(*columns)), "", ""))
        else:
            for suits in permutations(SUITS):
                relabel = dict(zip(suits, SUITS))
                hands = tuple(tuple(h[seat][x] for x in suits) for seat in rotated)
                forms.append((hands, relabel.get(strain, strain),
                              relabel[opening_lead[0]] + opening_lead[1:]))
    return digest(min(forms))



class Dedup:
    def __init__(self, families=(), near=()):
        self.families = set(families)
        self.near = set(near)

    def reason(self, candidate):
        if candidate.family in self.families:
            return "DUPLICATE_FAMILY"
        if candidate.near in self.near:
            return "POTENTIAL_NEAR_DUPLICATE"
        return None

    def add(self, candidate):
        self.families.add(candidate.family)
        self.near.add(candidate.near)
