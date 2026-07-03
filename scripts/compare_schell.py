"""Compute memcrib frequency-weighted discard regret vs the Schell optimum over
all 18,395 distinct hands (reproduces the table in doc/search.md)."""

from __future__ import annotations

import itertools
import os
import random

import discard_ev  # sibling script: hand enumeration + the Schell-EV oracle/cache

from memcrib import discard as mem_discard
from memcrib.ref import schell
from memcrib.score import score_hand

DEALS_PER_GAME = 4.42  # each player is dealer/pone ~4.42x per ~8.83-deal game


def keepmost_discard(hand: list[str], is_dealer: bool) -> tuple[list[str], list[str]]:
    """Keep the 4 cards with the highest expected hand value; ignore the crib."""
    best = None
    for toss in itertools.combinations(hand, 2):
        keep = [c for c in hand if c not in toss]
        he = schell.hand_ev(keep, list(toss))
        if best is None or he > best[0]:
            best = (he, keep, list(toss))
    assert best is not None
    return best[1], best[2]


def random_discard(
    hand: list[str], is_dealer: bool, rng: random.Random
) -> tuple[list[str], list[str]]:
    toss = rng.sample(hand, 2)
    keep = [c for c in hand if c not in toss]
    return keep, toss


def _discard_totals(ranks, hand, cache):
    """The 15 discards' (dealer_total, pone_total) from the cache, keyed by the
    suited toss set."""
    tosses = list(itertools.combinations(hand, 2))
    totals = cache["".join(ranks)]  # 15 (d, p) in combinations order
    dts = {frozenset(t): totals[i][0] for i, t in enumerate(tosses)}
    pts = {frozenset(t): totals[i][1] for i, t in enumerate(tosses)}
    return tosses, dts, pts


def discard_table() -> None:
    """Frequency-weighted regret (points given up per deal vs the Schell optimum)
    for each discarder, dealer and pone. Requires the precomputed discard_ev.csv."""
    if not os.path.exists(discard_ev.CSV_PATH):
        raise SystemExit(
            f"discard_ev.csv not found at {discard_ev.CSV_PATH}\n"
            "Generate it once (~10 min) with:\n"
            "    python scripts/discard_ev.py"
        )
    cache = discard_ev.load()
    names = ["random discard", "keep-most-points", "MEMCRIB", "Schell optimum"]
    acc = {n: [0.0, 0.0] for n in names}
    total_w = 0
    for ranks in discard_ev.distinct_hands():
        w = discard_ev.hand_weight(ranks)
        total_w += w
        hand = discard_ev.hand_from_ranks(ranks)
        tosses, dts, pts = _discard_totals(ranks, hand, cache)
        ksc = {
            frozenset(t): score_hand([c for c in hand if c not in t], None)
            for t in tosses
        }
        d_opt, p_opt = max(dts.values()), max(pts.values())
        keys = list(dts)
        # random: expected regret = optimum minus the mean over all 15 discards
        acc["random discard"][0] += w * (d_opt - sum(dts.values()) / len(keys))
        acc["random discard"][1] += w * (p_opt - sum(pts.values()) / len(keys))
        # keep-most: the max raw-keep-score discard (same pick for both roles)
        km = max(keys, key=lambda k: ksc[k])
        acc["keep-most-points"][0] += w * (d_opt - dts[km])
        acc["keep-most-points"][1] += w * (p_opt - pts[km])
        # memcrib
        _, md = mem_discard.discard(list(hand), True)
        _, mp = mem_discard.discard(list(hand), False)
        acc["MEMCRIB"][0] += w * (d_opt - dts[frozenset(md)])
        acc["MEMCRIB"][1] += w * (p_opt - pts[frozenset(mp)])
        # Schell optimum is 0 by definition
    print(
        "discard regret vs Schell optimum (18,395 distinct hands, weighted by deal "
        f"frequency; sum of weights = C(52,6) = {total_w:,}):\n"
    )
    print(
        f"| {'strategy':<22} | {'dealer/deal':>11} | {'pone/deal':>9} | {'per game':>9} |"
    )
    print(f"|{'-' * 24}|{'-' * 13}|{'-' * 11}|{'-' * 11}|")
    for n in names:
        d = acc[n][0] / total_w
        p = acc[n][1] / total_w
        print(
            f"| {n:<22} | {d:>11.3f} | {p:>9.3f} | {DEALS_PER_GAME * (d + p):>7.2f} pts |"
        )


if __name__ == "__main__":
    discard_table()
