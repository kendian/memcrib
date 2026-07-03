"""Precompute the Schell discard EVs for all 18,395 distinct hands.

For each distinct 6-rank multiset, the 15 possible discards' (dealer_total,
pone_total) = exact 46-cut hand EV +/- the Schell crib EV. Computing these live is
slow (~10 min: 46-cut hand_ev x 15 discards x 18,395 hands), so generate them once
into discard_ev.csv and let the benchmark load them instead of recomputing.

CSV format: one row per hand -- the sorted rank string, then 15 (dealer_total,
pone_total) pairs in the order of itertools.combinations(hand_from_ranks(ranks), 2).

    python scripts/discard_ev.py        # generate once (~10 min)
"""

from __future__ import annotations

import csv
import itertools
import math
import os

from memcrib.cards import RANKS, SUITS
from memcrib.ref import schell

CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "discard_ev.csv")


def distinct_hands():
    """Every distinct 6-rank multiset (<=4 of any rank): 18,395 of them."""
    for combo in itertools.combinations_with_replacement(RANKS, 6):
        if all(combo.count(r) <= 4 for r in set(combo)):
            yield combo


def hand_from_ranks(ranks) -> list[str]:
    """Flush-free concrete hand: suits round-robin so no flush is ever possible.
    The generator and the loader MUST agree on this layout so the cached discard
    order lines up."""
    return [rank + SUITS[i % len(SUITS)] for i, rank in enumerate(ranks)]


def hand_weight(ranks) -> int:
    """How many actual 6-card deals share this rank multiset: prod C(4, count).
    The weights sum to C(52, 6) = 20,358,520."""
    return math.prod(math.comb(4, list(ranks).count(r)) for r in set(ranks))


def generate(path: str = CSV_PATH) -> int:
    """Compute and write the EV oracle. Returns the number of hands written."""
    n = 0
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        for ranks in distinct_hands():
            hand = hand_from_ranks(ranks)
            row: list = ["".join(ranks)]
            for toss in itertools.combinations(hand, 2):
                keep = [c for c in hand if c not in toss]
                he = schell.hand_ev(keep, list(toss))
                dc, pc = schell.discard_ev(list(toss))
                row += [f"{he + dc:.6f}", f"{he - pc:.6f}"]
            w.writerow(row)
            n += 1
    return n


def load(path: str = CSV_PATH) -> dict[str, list[tuple[float, float]]]:
    """rank-string -> list of 15 (dealer_total, pone_total), in combinations order."""
    out: dict[str, list[tuple[float, float]]] = {}
    with open(path) as f:
        for row in csv.reader(f):
            v = [float(x) for x in row[1:]]
            out[row[0]] = [(v[i], v[i + 1]) for i in range(0, len(v), 2)]
    return out


if __name__ == "__main__":
    print(f"generating {CSV_PATH} (~10 min)...")
    count = generate()
    print(f"wrote {count} hands to {CSV_PATH}")
