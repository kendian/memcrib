"""Schell-optimal discard reference.

The expected-points-optimal discard: keep the 4-card hand maximizing exact hand
EV (averaged over all 46 cuts) plus (dealer) or minus (pone) the expected crib
value from Michael Schell's static tables. This is the discard Myers' "Cribbage
Discards" (2020) reproduces.
"""

from __future__ import annotations

import itertools

from memcrib.cards import DECK, INDEX_DICT
from memcrib.score import score_hand

# Schell's expected-crib tables to 2 decimal places, suit-ignored, indexed by
# rank (A=0..K=12). Source: http://www.cribbageforum.com/SchellDiscard.htm,
# derived from Hessel, Rasmussen and Bowman
DISCARD_TABLE_DEALER = [
    [5.38, 4.23, 4.52, 5.43, 5.45, 3.85, 3.85, 3.80, 3.40, 3.42, 3.65, 3.42, 3.41],
    [4.23, 5.72, 7.00, 4.52, 5.45, 3.93, 3.81, 3.66, 3.71, 3.55, 3.84, 3.58, 3.52],
    [4.52, 7.00, 5.94, 4.91, 5.97, 3.81, 3.58, 3.92, 3.78, 3.57, 3.90, 3.59, 3.67],
    [5.43, 4.52, 4.91, 5.63, 6.48, 3.85, 3.72, 3.83, 3.72, 3.59, 3.88, 3.59, 3.60],
    [5.45, 5.45, 5.97, 6.48, 8.79, 6.63, 6.01, 5.48, 5.43, 6.66, 7.00, 6.63, 6.66],
    [3.85, 3.93, 3.81, 3.85, 6.63, 5.76, 4.98, 4.63, 5.13, 3.17, 3.41, 3.23, 3.13],
    [3.85, 3.81, 3.58, 3.72, 6.01, 4.98, 5.92, 6.53, 4.04, 3.23, 3.53, 3.23, 3.26],
    [3.80, 3.66, 3.92, 3.83, 5.48, 4.63, 6.53, 5.45, 4.72, 3.80, 3.52, 3.19, 3.16],
    [3.40, 3.71, 3.78, 3.72, 5.43, 5.13, 4.04, 4.72, 5.16, 4.29, 3.97, 2.99, 3.06],
    [3.42, 3.55, 3.57, 3.59, 6.66, 3.17, 3.23, 3.80, 4.29, 4.76, 4.61, 3.31, 2.84],
    [3.65, 3.84, 3.90, 3.88, 7.00, 3.41, 3.53, 3.52, 3.97, 4.61, 5.33, 4.81, 3.96],
    [3.42, 3.58, 3.59, 3.59, 6.63, 3.23, 3.23, 3.19, 2.99, 3.31, 4.81, 4.79, 3.46],
    [3.41, 3.52, 3.67, 3.60, 6.66, 3.13, 3.26, 3.16, 3.06, 2.84, 3.96, 3.46, 4.58],
]

DISCARD_TABLE_PONE = [
    [6.02, 5.07, 5.07, 5.72, 6.01, 4.91, 4.89, 4.85, 4.55, 4.48, 4.68, 4.33, 4.30],
    [5.07, 6.38, 7.33, 5.33, 6.11, 4.97, 4.97, 4.94, 4.70, 4.59, 4.81, 4.56, 4.45],
    [5.07, 7.33, 6.68, 5.96, 6.78, 4.87, 5.01, 5.05, 4.87, 4.63, 4.86, 4.59, 4.48],
    [5.72, 5.33, 5.96, 6.53, 7.26, 5.34, 4.88, 4.94, 4.68, 4.53, 4.85, 4.46, 4.36],
    [6.01, 6.11, 6.78, 7.26, 9.37, 7.47, 7.00, 6.30, 6.15, 7.41, 7.76, 7.34, 7.25],
    [4.91, 4.97, 4.87, 5.34, 7.47, 7.08, 6.42, 5.86, 6.26, 4.31, 4.57, 4.22, 4.14],
    [4.89, 4.97, 5.01, 4.88, 7.00, 6.42, 7.14, 7.63, 5.26, 4.31, 4.68, 4.32, 4.27],
    [4.85, 4.94, 5.05, 4.94, 6.30, 5.86, 7.63, 6.82, 5.83, 5.10, 4.59, 4.31, 4.20],
    [4.55, 4.70, 4.87, 4.68, 6.15, 6.26, 5.26, 5.83, 6.39, 5.43, 4.96, 4.11, 4.03],
    [4.48, 4.59, 4.63, 4.53, 7.41, 4.31, 4.31, 5.10, 5.43, 6.08, 5.63, 4.61, 3.88],
    [4.68, 4.81, 4.86, 4.85, 7.76, 4.57, 4.68, 4.59, 4.96, 5.63, 6.42, 5.46, 4.77],
    [4.33, 4.56, 4.59, 4.46, 7.34, 4.22, 4.32, 4.31, 4.11, 4.61, 5.46, 5.79, 4.49],
    [4.30, 4.45, 4.48, 4.36, 7.25, 4.14, 4.27, 4.20, 4.03, 3.88, 4.77, 4.49, 5.65],
]


def _canon_keep(keep: list[str]) -> tuple[tuple[str, ...], ...]:
    """Suit-canonical key for a keep: the multiset of per-suit rank groups.
    score_hand sees suits only through flushes and nobs, and both are
    determined by this partition, so suit-isomorphic keeps share a key."""
    groups: dict[str, list[str]] = {}
    for c in keep:
        groups.setdefault(c[1:], []).append(c[:1])
    return tuple(
        sorted(tuple(sorted(g, key=INDEX_DICT.__getitem__)) for g in groups.values())
    )


# sum of show scores over all 48 non-keep cuts, by suit class. the domain is
# finite and small (1,820 rank multisets x a handful of suit partitions), so
# the cache is bounded by construction
_S48_CACHE: dict[tuple[tuple[str, ...], ...], int] = {}


def _s48(keep: list[str]) -> int:
    """Sum of score_hand(keep, cut) over all 48 cards outside the keep."""
    key = _canon_keep(keep)
    v = _S48_CACHE.get(key)
    if v is None:
        ks = set(keep)
        v = sum(score_hand(keep, cut) for cut in DECK if cut not in ks)
        _S48_CACHE[key] = v
    return v


def hand_ev(keep: list[str], discard: list[str]) -> float:
    """Exact expected hand score of a 4-card keep, averaged over the 46 cuts
    (the 2 discards can't be the cut, so they're excluded). Computed by
    decomposition: the cached sum over all 48 non-keep cuts, minus the scores
    at the two discarded cards -- identical to summing the 46 cuts directly,
    but the expensive part depends on the keep alone and caches by suit class.
    """
    keep = [c.upper() for c in keep]
    discard = [c.upper() for c in discard]
    total = _s48(keep) - score_hand(keep, discard[0]) - score_hand(keep, discard[1])
    return total / 46


def discard_ev(discard: list[str]) -> list[float]:
    """Expected crib value [dealer, pone] for a 2-card discard, from Schell."""
    r = [INDEX_DICT[c[:1].upper()] for c in discard]
    return [DISCARD_TABLE_DEALER[r[0]][r[1]], DISCARD_TABLE_PONE[r[0]][r[1]]]


def discard_total(keep: list[str], discard: list[str], is_dealer: bool) -> float:
    """Schell objective for one keep/discard: hand EV +/- expected crib value."""
    dealer_crib, pone_crib = discard_ev(discard)
    return hand_ev(keep, discard) + (dealer_crib if is_dealer else -pone_crib)


def discard(hand: list[str], is_dealer: bool) -> tuple[list[str], list[str]]:
    """Schell-optimal discard. Returns (keep, discard)."""
    best: tuple[float, list[str], list[str]] | None = None
    for toss in itertools.combinations(hand, 2):
        toss_l = list(toss)
        keep = [c for c in hand if c not in toss_l]
        total = discard_total(keep, toss_l, is_dealer)
        if best is None or total > best[0]:
            best = (total, keep, toss_l)
    assert best is not None
    return best[1], best[2]
