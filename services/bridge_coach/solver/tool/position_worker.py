#!/usr/bin/env python3
"""Offline DDS legacy C ABI via locally installed endplay 0.5.12.
Only Core-replayed explicit teaching fixtures. No network, no raw deal logs.
See https://github.com/dds-bridge/dds/blob/develop/doc/dll-description.md
"""
import ctypes as c
import hashlib
import importlib.metadata as md
import json
import sys

VERSION = "0.5.12"
RANKS = "23456789TJQKA"
SUITS = "SHDC"
SEATS = "NESW"

class Deal(c.Structure):
    _fields_ = [("trump", c.c_int), ("first", c.c_int),
                ("currentTrickSuit", c.c_int * 3), ("currentTrickRank", c.c_int * 3),
                ("remainCards", (c.c_uint * 4) * 4)]

class Future(c.Structure):
    _fields_ = [("nodes", c.c_int), ("cards", c.c_int),
                ("suit", c.c_int * 13), ("rank", c.c_int * 13),
                ("equals", c.c_int * 13), ("score", c.c_int * 13)]

class Info(c.Structure):
    _fields_ = [(k, c.c_int) for k in ("major", "minor", "patch")] + [
        ("versionString", c.c_char * 10)] + [(k, c.c_int) for k in
        ("system", "compiler", "constructor", "threading", "noOfThreads")] + [
        ("systemString", c.c_char * 512)]

def require(ok):
    if not ok:
        raise ValueError("invalid fixture or DDS response")

def card(code):
    require(isinstance(code, str) and len(code) == 2 and
            code[0] in SUITS and code[1] in RANKS)
    return SUITS.index(code[0]), RANKS.index(code[1]) + 2

def request_to_deal(r):
    require(isinstance(r, dict) and set(r) == {
        "schemaVersion", "scope", "hands", "trump", "first", "turn",
        "declarer", "completed", "won", "currentTrick", "legal"})
    require(type(r["schemaVersion"]) is int and r["schemaVersion"] == 1
            and r["scope"] == "OFFLINE_TEACHING_FIXTURE")
    require(all(isinstance(r[k], str) and r[k] in tuple(SEATS)
                for k in ("first", "turn", "declarer")))
    require(r["trump"] in ("S", "H", "D", "C", "NT"))
    require(type(r["completed"]) is int and 0 <= r["completed"] < 13
            and type(r["won"]) is int and 0 <= r["won"] <= r["completed"])
    left = 13 - r["completed"]
    require(isinstance(r["currentTrick"], list) and len(r["currentTrick"]) <= 3)
    d = Deal()
    d.trump = 4 if r["trump"] == "NT" else SUITS.index(r["trump"])
    d.first = SEATS.index(r["first"])
    require(SEATS[(d.first + len(r["currentTrick"])) % 4] == r["turn"])
    seen = set()
    played = set()
    for i, code in enumerate(r["currentTrick"]):
        suit, rank = card(code)
        require(code not in seen)
        seen.add(code)
        d.currentTrickSuit[i], d.currentTrickRank[i] = suit, rank
        played.add(SEATS[(d.first+i) % 4])
    require(isinstance(r["hands"], dict) and set(r["hands"]) == set(SEATS))
    for i, seat in enumerate(SEATS):
        h = r["hands"][seat]
        require(isinstance(h, list) and len(h) == left - (seat in played))
        for code in h:
            suit, rank = card(code)
            require(code not in seen)
            seen.add(code)
            d.remainCards[i][suit] |= 1 << rank
    legal = r["legal"]
    require(isinstance(legal, list) and len(legal) > 0)
    for code in legal: card(code)
    require(len(set(legal)) == len(legal) and set(legal) <= set(r["hands"][r["turn"]]))
    return d, left

def solve(r):
    d, left = request_to_deal(r)
    dist = md.distribution("endplay")
    require(dist.version == VERSION)
    files = [f for f in dist.files or [] if str(f).replace("\\","/").startswith("endplay/_dds/")
             and f.name in ("libdds.dylib", "libdds.so", "dds.dll")]
    require(len(files) == 1)
    path = dist.locate_file(files[0])
    binary_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    lib = c.CDLL(str(path))
    lib.SetMaxThreads.argtypes = [c.c_int]
    lib.SetMaxThreads.restype = None
    lib.SetMaxThreads(1)
    lib.GetDDSInfo.argtypes = [c.POINTER(Info)]
    lib.GetDDSInfo.restype = None
    info = Info()
    lib.GetDDSInfo(c.byref(info))
    require((info.major, info.minor, info.patch) == (2, 9, 0))
    lib.SolveBoard.argtypes = [Deal,c.c_int,c.c_int,c.c_int,c.POINTER(Future),c.c_int]
    lib.SolveBoard.restype = c.c_int
    f = Future()
    require(lib.SolveBoard(d, -1, 3, 1, c.byref(f), 0) == 1 and 1 <= f.cards <= 13)
    values = {}
    same_side = SEATS.index(r["turn"]) % 2 == SEATS.index(r["declarer"]) % 2
    for i in range(f.cards):
        require(0 <= f.suit[i] < 4 and 2 <= f.rank[i] <= 14 and 0 <= f.score[i] <= left)
        mask = (1 << f.rank[i]) | f.equals[i]
        require(mask & ~0x7ffc == 0)
        for rank in range(2,15):
            if mask & (1 << rank):
                code = SUITS[f.suit[i]] + RANKS[rank-2]
                require(code not in values)
                values[code] = r["won"] + (f.score[i] if same_side else left-f.score[i])
    require(set(values) == set(r["legal"]))
    return {"schemaVersion":1, "scope":"DOUBLE_DUMMY_ONLY", "endplayVersion":VERSION,
            "ddsVersion":f"{info.major}.{info.minor}.{info.patch}", "binarySha256":binary_hash,
            "declarerTotalTricks":values}

def main():
    try:
        data = sys.stdin.buffer.read(8193)
        require(len(data) <= 8192)
        response = solve(json.loads(data.decode("utf-8")))
        sys.stdout.write(json.dumps(response, separators=(",",":")))
    except Exception:
        sys.stderr.write("COACH_DDS_FAILURE\n")
        return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())
