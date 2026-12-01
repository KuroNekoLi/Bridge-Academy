"""Read-only private fingerprint screening, not corpus import or training."""
import hashlib
import json
from pathlib import Path
from .identity import canonical, Dedup
from .templates import SEATS, SUITS, RANKS, parse_pbn


def screen_corpus(path, expected_sha256, expected_count=5000):
    data = Path(path).expanduser().read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    if sha != expected_sha256:
        raise ValueError("CORPUS_HASH_MISMATCH")
    families, near, ids = set(), set(), set()
    for line in data.splitlines():
        row = json.loads(line)
        h = row["hands_shdc"]
        if set(h) != set(SEATS) or row["id"] in ids:
            raise ValueError("CORPUS_ROW_INVALID")
        # Normalize for fingerprinting only, not a legality certificate.
        pbn = "N:"+" ".join(h[s].replace("-", "") for s in SEATS)
        parsed = parse_pbn(pbn)
        cards = [x+r for s in SEATS for x in SUITS for r in parsed[s][x]]
        if (any(sum(map(len, parsed[s].values())) != 13 for s in SEATS)
            or len(cards) != 52 or len(set(cards)) != 52):
            raise ValueError("CORPUS_FINGERPRINT_INPUT_INVALID")
        normalized = "N:"+" ".join(".".join(
            "".join(r for r in RANKS if r in parsed[s][x]) for x in SUITS) for s in SEATS)
        families.add(canonical(normalized, "S"))
        near.add(canonical(normalized, "S", coarse=True))
        ids.add(row["id"])
    if len(ids) != expected_count:
        raise ValueError("CORPUS_COUNT_MISMATCH")
    return Dedup(families,near), {"sha256":sha, "records":len(ids),
                                 "family_fingerprints":len(families),
                                 "near_fingerprints":len(near),
                                 "scope":"EXACT_ROTATION_SUIT_AND_COARSE_HONOR_SHAPE_ONLY"}
