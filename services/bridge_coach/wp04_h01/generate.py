"""Targeted H01 refinement, retaining the unchanged v1 seed contract."""
from collections import Counter
import time
from generator.core import CoreUnavailable
from generator.pipeline import Candidate, seed_for, validate
from generator.templates import TEMPLATES, parse_pbn
from .models import hypotheses

TECHNIQUES=("ENTRY_MANAGEMENT","SAFETY_PLAY")


def generate_refined(core, technique, seed, count, attempts, seconds, core_rev, index):
    if (technique not in TECHNIQUES or type(seed) is not int or
        type(count) is not int or not 1<=count<=64 or
        type(attempts) is not int or not 1<=attempts<=1000000 or
        not 0<seconds<=300):
        raise ValueError("INVALID_H01_BUDGET")
    template=TEMPLATES[technique]
    start=time.monotonic()
    deadline=start+seconds
    used=sampled=0
    rejected=Counter()
    accepted=[]
    stop="ATTEMPT_BUDGET"
    while used<attempts and len(accepted)<count:
        remaining=deadline-time.monotonic()
        if remaining<=0:
            stop="TIME_BUDGET";break
        seeds=[seed_for(seed,i) for i in range(used,min(used+256,attempts))]
        try: deals=core.sample(seeds,remaining)
        except CoreUnavailable:
            stop="CORE_UNAVAILABLE_OR_TIMEOUT";break
        sampled+=len(seeds)
        for pbn,cs in zip(deals,seeds):
            if time.monotonic()>=deadline:
                stop="TIME_BUDGET";break
            attempt=used;used+=1
            opening=template.match(parse_pbn(pbn))
            if not opening:
                rejected["V1_STRUCTURE_MISS"]+=1;continue
            c=Candidate(pbn,technique,template.level,template.strain,opening,
                        seed,attempt,cs,core_rev)
            comparisons=list(hypotheses(c))
            if not comparisons:
                rejected["H01_STRUCTURE_MISS"]+=1;continue
            reason=index.reason(c)
            if reason:
                rejected[reason]+=1;continue
            v=validate(c,core,deadline-time.monotonic())
            if not any(e.stage=="CORE" and e.status=="PASS" for e in v.evidence):
                rejected["CORE_REJECTED_OR_UNKNOWN"]+=1
                if v.status!="REJECTED":
                    stop="CORE_UNAVAILABLE_OR_TIMEOUT";break
                continue
            index.add(c)
            accepted.append((c,comparisons[0]))
            if len(accepted)==count:
                stop="TARGET_REACHED";break
        if stop in ("TIME_BUDGET","CORE_UNAVAILABLE_OR_TIMEOUT"):break
    assert used==len(accepted)+sum(rejected.values())
    return accepted,{"technique":technique,"requested":count,"accepted":len(accepted),
                     "attempts_examined":used,"deals_sampled":sampled,
                     "rejections":dict(rejected),"stop":stop,
                     "elapsed_seconds":round(time.monotonic()-start,6)}
