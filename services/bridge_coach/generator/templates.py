"""Structural predicates only. Technique labels are hypotheses, not proofs."""
from dataclasses import dataclass
import re

SEATS = "NESW"
SUITS = "SHDC"
RANKS = "AKQJT98765432"
VERSION = "1"


def parse_pbn(pbn):
    # Parse Core's normalized PBN for structural features, not legal play.
    if not isinstance(pbn, str) or not pbn.startswith("N:"):
        raise ValueError("INVALID_NORMALIZED_PBN")
    tokens = pbn[2:].split()
    if len(tokens) != 4:
        raise ValueError("INVALID_NORMALIZED_PBN")
    hands = {}
    for seat, token in zip(SEATS, tokens):
        groups = token.split(".")
        if len(groups) != 4 or any(not re.fullmatch(r"[AKQJT98765432]*", g) for g in groups):
            raise ValueError("INVALID_NORMALIZED_PBN")
        hands[seat] = dict(zip(SUITS, groups))
    return hands


def hcp(hand):
    return sum({"A": 4, "K": 3, "Q": 2, "J": 1}.get(r, 0)
               for suit in SUITS for r in hand[suit])


def side(h, suit):
    return h["N"][suit] + h["S"][suit]


def lead(h, suits):
    # A deliberately specified synthetic training lead, not inferred bidding.
    for suit in suits:
        holding = h["W"][suit]
        if holding:
            return suit + holding[0]
    return None


@dataclass(frozen=True)
class Template:
    id: str
    level: int
    strain: str
    hypothesis: str

    def match(self, h):
        """Return chosen lead or None. Does NOT establish makeability."""
        n, s = h["N"], h["S"]
        points = hcp(n) + hcp(s)
        if self.id == "ENTRY_MANAGEMENT":
            # Dummy long suit, limited external top-card entries, short hand
            # holding at least two cards in that suit.
            if not 22 <= points <= 32:
                return None
            for suit in SUITS:
                if (len(n[suit]) >= 5 and len(s[suit]) in (2, 3)
                    and "A" in n[suit] and "K" not in side(h, suit)
                    and sum("A" in n[x] or "K" in n[x] for x in SUITS if x != suit) <= 1):
                    return lead(h, [x for x in SUITS if x != suit])
        elif self.id == "SAFETY_PLAY":
            trump = side(h, "S")
            if (20 <= points <= 32 and len(trump) == 9 and
                "A" in trump and "K" in trump and "Q" not in trump and
                any(len(n[x]) <= 2 and len(s[x]) >= 3 for x in "HDC")):
                return lead(h, "HDC")
        elif self.id == "COMBINING_CHANCES":
            if not 24 <= points <= 33:
                return None
            suits = [x for x in SUITS if "A" in side(h,x) and "K" in side(h,x)
                     and "Q" not in side(h,x) and 5 <= len(side(h,x)) <= 8]
            if len(suits) >= 2:
                return lead(h, [x for x in SUITS if x not in suits] or SUITS)
        return None


TEMPLATES = {
    t.id: t for t in (
        Template("ENTRY_MANAGEMENT", 3, "NT", "Long dummy suit with limited outside entries"),
        Template("SAFETY_PLAY", 4, "S", "Nine-card trump suit missing queen; short dummy side suit"),
        Template("COMBINING_CHANCES", 3, "NT", "Two candidate suits missing queens"),
    )
}
