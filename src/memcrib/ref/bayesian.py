"""Bayesian rollout pegging strategy.

The opponent's held cards are unknown, so each legal play is scored by the
expected net pegging over the opponent holdings consistent with the cards
seen, each rollout finished with a strong base policy. The expectation is
computed exactly whenever it can be: the holdings are a small, enumerable set
of rank multisets whose count collapses as the opponent plays (~1,500 at their
first card, 13 at their last), so when it is within ``n_samples`` they are all
enumerated with exact combinatorial weights -- zero sampling error, and never
more rollouts than there are holdings. Only above ``n_samples`` does the
estimate fall back to uniform sampling. ``n_samples >= MAX_HOLDINGS`` never
samples: fully exact and deterministic, no rng consumed.

The pegger needs game history: `seen` (your six + cut + every card the opponent
has played, including across go/31 resets) and `opp_left` (num cards the
opponent still holds)."""

from __future__ import annotations

import random
from collections import Counter
from collections.abc import Callable
from functools import lru_cache
from itertools import combinations_with_replacement
from math import comb, prod

from memcrib.cards import INDEX_DICT, RANKS, VALUE_DICT
from memcrib.pegging import peg_points

Policy = Callable[[list[str], list[str], int], str]
Decider = Callable[[list[str], list[str], int, list[str], list[str]], str]
Hand = tuple[str, ...]

# C(16, 4): an upper bound on the number of distinct 4-card holdings, so
# n_samples of at least this is fully exact and never samples
MAX_HOLDINGS = comb(16, 4)


def base_play(legal: list[str], pile: list[str], count: int) -> str:
    """The fixed rollout base policy used to finish bayesian continuations: take
    the most immediate pegging points, breaking ties (and the no-score lead/follow
    case) by an ordered defensive preference -- keep the count under 5, avoid
    leaving it at 5/10/21, don't make a pair, play the highest card -- with a final
    lowest-rank tiebreak for determinism.
    """
    scored = [(peg_points(pile + [c], count + VALUE_DICT[c]), c) for c in legal]
    best = max(s for s, _ in scored)
    cands = [c for s, c in scored if s == best]

    def key(c: str) -> tuple[float, ...]:
        v = count + VALUE_DICT[c]
        return (
            0.0 if v < 5 else 1.0,  # keep the count under 5
            1.0 if v in (5, 10, 21) else 0.0,  # avoid leaving it at 5/10/21
            1.0 if (pile and pile[-1] == c) else 0.0,  # don't make a pair
            float(-INDEX_DICT[c]),  # play the highest card
            float(INDEX_DICT[c]),  # final lowest-rank tiebreak
        )

    return min(cands, key=key)


def as_decider(policy: Policy) -> Decider:
    """Lift a (legal, pile, count) policy to a full-info decider."""
    return lambda legal, pile, count, mine, opp: policy(legal, pile, count)


# base_play is deterministic, so its choice is cacheable; the same (legal,
# pile) situations recur across rollouts (measured ~88% hit rate at 256k
# entries), and a hit skips the policy's internal candidate scoring
@lru_cache(maxsize=262_144)
def _base_choice(legal: tuple[str, ...], pile: tuple[str, ...], count: int) -> str:
    return base_play(list(legal), list(pile), count)


# the played-card scoring recurs even harder: pile streams are dominated by
# short piles (measured ~97% hit rate at just 16k entries)
@lru_cache(maxsize=65_536)
def _pts(pile: tuple[str, ...], count: int) -> int:
    return peg_points(list(pile), count)


def cached_base(
    legal: list[str], pile: list[str], count: int, mine: list[str], opp: list[str]
) -> str:
    """The default rollout decider: base_play served through a bounded cache
    (identical choices, base_play stays the definition of the policy)."""
    return _base_choice(tuple(legal), tuple(pile), count)


_DEFAULT_BASE: Decider = cached_base


def simulate_pegging(
    a_hand: list[str],
    b_hand: list[str],
    a_decide: Decider,
    b_decide: Decider,
    pile: list[str] | None = None,
    count: int = 0,
    last: int = -1,
) -> tuple[int, int]:
    """General pegging engine: player A moves first; ``pile``/``count`` may carry
    a mid-stack state and ``last`` who played into it. Returns (a_pegs, b_pegs)."""
    hands = [list(a_hand), list(b_hand)]
    decide = [a_decide, b_decide]
    pegs = [0, 0]
    pile = [] if pile is None else list(pile)
    turn = 0
    passes = 0
    remaining = len(hands[0]) + len(hands[1])

    while remaining > 0:
        hand = hands[turn]
        opp = 1 - turn
        legal = [c for c in hand if count + VALUE_DICT[c] <= 31]
        if legal:
            card = decide[turn](legal, pile, count, hand, hands[opp])
            hand.remove(card)
            count += VALUE_DICT[card]
            pile.append(card)
            pegs[turn] += _pts(tuple(pile), count)
            last = turn
            remaining -= 1
            passes = 0
            if count == 31:
                count, pile = 0, []
            turn = opp
        else:
            passes += 1
            if passes >= 2:
                pegs[last] += 1
                count, pile, passes = 0, [], 0
                turn = 1 - last
            else:
                turn = opp

    if count != 0 and last != -1:
        pegs[last] += 1
    return pegs[0], pegs[1]


def _available_pool(seen: list[str]) -> list[str]:
    """Ranks still available to be in the opponent's hand (4 each minus seen)."""
    used = Counter(seen)
    pool: list[str] = []
    for r in RANKS:
        pool += [r] * (4 - used.get(r, 0))
    return pool


def enumerate_holdings(seen: list[str], k: int) -> list[tuple[Hand, int]]:
    """Every distinct rank multiset of ``k`` cards the opponent can hold given
    the ``seen`` cards, with its combinatorial weight prod C(available_r, m_r)
    -- the number of suit-distinct deals realizing it. The weights sum to
    C(total unseen, k), so the weighted average over holdings is the exact
    expectation that uniform sampling estimates."""
    used = Counter(seen)
    avail = {r: max(0, 4 - used.get(r, 0)) for r in RANKS}
    ranks = [r for r in RANKS if avail[r] > 0]
    out: list[tuple[Hand, int]] = []
    for m in combinations_with_replacement(ranks, k):
        c = Counter(m)
        if all(c[r] <= avail[r] for r in c):
            out.append((m, prod(comb(avail[r], c[r]) for r in c)))
    return out


def count_holdings(seen: list[str], k: int) -> int:
    """How many distinct holdings enumerate_holdings would return, computed
    without materializing them: the coefficient of x^k in the product over
    ranks of (1 + x + ... + x^available_r)."""
    used = Counter(seen)
    coeffs = [1] + [0] * k
    for r in RANKS:
        a = max(0, 4 - used.get(r, 0))
        if a == 0:
            continue
        new = [0] * (k + 1)
        for i, c in enumerate(coeffs):
            if c:
                for j in range(min(a, k - i) + 1):
                    new[i + j] += c
        coeffs = new
    return coeffs[k]


def bayesian_peg_values(
    legal: list[str],
    pile: list[str],
    count: int,
    mine: list[str],
    opp_left: int,
    seen: list[str],
    *,
    weights: tuple[float, float] = (1.0, 1.0),
    n_samples: int = 16,
    rng: random.Random | None = None,
    base: Decider | None = None,
) -> dict[str, float]:
    """Per-card score ``w_me*E[my pegs] - w_opp*E[opp pegs]`` over the opponent
    holdings consistent with ``seen``, each rollout finished with ``base``.
    When the number of distinct holdings is within ``n_samples`` they are all
    enumerated with exact combinatorial weights (zero sampling error, never
    more rollouts than holdings); above it, ``n_samples`` holdings are sampled
    uniformly. All cards are scored against the SAME holdings (paired)."""
    base = base or _DEFAULT_BASE
    w_me, w_opp = weights
    holdings: list[tuple[Hand, int]]
    if opp_left <= 0:
        holdings = [((), 1)]
    elif count_holdings(seen, opp_left) <= n_samples:
        holdings = enumerate_holdings(seen, opp_left) or [((), 1)]
    else:
        pool = _available_pool(seen)
        rng = rng if rng is not None else random.Random()
        holdings = [(tuple(rng.sample(pool, opp_left)), 1) for _ in range(n_samples)]
    total_w = sum(w for _, w in holdings)

    values: dict[str, float] = {}
    for card in dict.fromkeys(legal):
        rest = list(mine)
        rest.remove(card)
        new_count = count + VALUE_DICT[card]
        pts = peg_points(pile + [card], new_count)
        if new_count == 31:
            cont_pile, cont_count, last = [], 0, -1
        else:
            cont_pile, cont_count, last = pile + [card], new_count, 1
        my_sum = opp_sum = 0.0
        for opp, w in holdings:
            opp_pegs, my_pegs = simulate_pegging(
                list(opp), rest, base, base, cont_pile, cont_count, last
            )
            extra = 1 if (not rest and not opp and new_count != 31) else 0
            my_sum += w * (pts + extra + my_pegs)
            opp_sum += w * opp_pegs
        values[card] = w_me * (my_sum / total_w) - w_opp * (opp_sum / total_w)
    return values


def bayesian_peg_decide(
    legal: list[str],
    pile: list[str],
    count: int,
    mine: list[str],
    opp_left: int,
    seen: list[str],
    *,
    weights: tuple[float, float] = (1.0, 1.0),
    n_samples: int = 16,
    rng: random.Random | None = None,
    base: Decider | None = None,
) -> str:
    """Pick the legal card maximizing the bayesian per-card value (ties -> high
    card)."""
    if len(legal) == 1:
        return legal[0]
    values = bayesian_peg_values(
        legal,
        pile,
        count,
        mine,
        opp_left,
        seen,
        weights=weights,
        n_samples=n_samples,
        rng=rng,
        base=base,
    )
    return max(legal, key=lambda c: (values[c], -INDEX_DICT[c]))


class BayesianPegger:
    """Bayesian rollout pegging reference. ``peg(mine, pile, count, seen,
    opp_left)`` returns a card, or None on a forced "go".

    ``n_samples`` is a per-decision budget, not a flat sample count: whenever
    the distinct consistent holdings fit within it, they are enumerated with
    exact weights instead of sampled (the support collapses as the opponent
    plays, so late decisions are exact even at small budgets). At
    ``n_samples >= MAX_HOLDINGS`` no decision ever samples: the pegger is the
    exact expectation, deterministic, and needs no rng."""

    def __init__(
        self,
        *,
        n_samples: int = 16,
        weights: tuple[float, float] = (1.0, 1.0),
        rng: random.Random | None = None,
        base: Decider | None = None,
    ) -> None:
        self.n_samples = n_samples
        self.weights = weights
        self.rng = rng if rng is not None else random.Random()
        self.base = base or _DEFAULT_BASE

    def peg(
        self,
        mine: list[str],
        pile: list[str],
        count: int,
        seen: list[str],
        opp_left: int,
    ) -> str | None:
        legal = [c for c in mine if count + VALUE_DICT[c] <= 31]
        if not legal:
            return None  # nothing playable -> "go"
        return bayesian_peg_decide(
            legal,
            pile,
            count,
            mine,
            opp_left,
            seen,
            weights=self.weights,
            n_samples=self.n_samples,
            rng=self.rng,
            base=self.base,
        )
