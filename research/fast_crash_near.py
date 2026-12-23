"""Entry 143 follow-up, chosen after the results: the two near misses, A and B, on neighbouring settings.

    python3 -m research.fast_crash_near
"""
from concurrent.futures import ProcessPoolExecutor

from research.fast_crash import load, one, line

if __name__ == "__main__":
    era = load(); jobs = [("", 0, {})] + [("A", 0, {"ma": m}) for m in (150, 180, 220, 250)] + [("A", 0, {"half": h}) for h in (.25, .75)] + [("B", 0, {"ma": m}) for m in (150, 180, 220, 250)]
    with ProcessPoolExecutor(4) as ex: R = [r for _, r in ex.map(one, jobs)]
    for (k, _, par), r in list(zip(jobs, R))[1:]: line(f"{k} {par}", r, R[0], era)
