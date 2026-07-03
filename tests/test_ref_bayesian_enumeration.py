import random
from math import comb

from memcrib.cards import RANKS
from memcrib.ref.bayesian import (
    MAX_HOLDINGS,
    BayesianPegger,
    bayesian_peg_values,
    count_holdings,
    enumerate_holdings,
)


def _exact() -> BayesianPegger:
    # n_samples >= MAX_HOLDINGS never samples: exact and deterministic
    return BayesianPegger(n_samples=MAX_HOLDINGS)


def test_enumerate_holdings_weights_sum_to_the_deal_count() -> None:
    # seen = my six + the cut (7 cards): 45 cards remain, so the weights over
    # all 4-card holdings must sum to C(45, 4)
    seen = ["5", "5", "4", "6", "J", "K", "9"]
    holdings = enumerate_holdings(seen, 4)
    assert sum(w for _, w in holdings) == comb(45, 4)
    # no holding may exceed the unseen supply of a rank
    for h, _ in holdings:
        assert all(h.count(r) + seen.count(r) <= 4 for r in set(h))


def test_count_holdings_matches_enumeration() -> None:
    # the coefficient DP must agree with materialized enumeration everywhere
    rng = random.Random(5)
    deck = [r for r in RANKS for _ in range(4)]
    for _ in range(50):
        seen = rng.sample(deck, rng.randint(7, 44))
        for k in range(1, 5):
            assert count_holdings(seen, k) == len(enumerate_holdings(seen, k))


def test_forced_support_is_exact_at_any_budget() -> None:
    # 50 cards seen (including mine): the opponent's two cards are forced, so
    # every budget takes the enumerate branch and values are identical
    mine = ["5", "6"]
    seen = [r for r in RANKS for _ in range(4) if r not in ("5", "6", "T", "K")]
    seen += ["5"] * 4 + ["6"] * 4 + ["T"] * 3 + ["K"] * 3
    exact = bayesian_peg_values(mine, ["4"], 4, mine, 2, seen, n_samples=MAX_HOLDINGS)
    tiny = bayesian_peg_values(mine, ["4"], 4, mine, 2, seen, n_samples=1)
    assert exact == tiny


def test_exact_values_sit_within_sampling_error_of_a_sampled_budget() -> None:
    # a budget below the support samples; the exact expectation must sit
    # within sampling error of it (seeded, so this is deterministic)
    mine = ["2", "7", "8", "Q"]
    seen = mine + ["5", "5", "A", "J", "3"]
    pile, count, opp_left = ["5"], 5, 4
    assert count_holdings(seen, opp_left) > 500  # the budget below really samples
    ev = bayesian_peg_values(
        mine, pile, count, mine, opp_left, seen, n_samples=MAX_HOLDINGS
    )
    sv = bayesian_peg_values(
        mine, pile, count, mine, opp_left, seen, n_samples=500, rng=random.Random(1)
    )
    for card in ev:
        assert abs(ev[card] - sv[card]) < 0.4


def test_exact_pegger_is_deterministic_without_a_seed() -> None:
    mine = ["3", "7", "9", "T"]
    args = (mine, ["6"], 6, mine + ["6"], 4)
    assert _exact().peg(*args) == _exact().peg(*args)


def test_exact_pegger_returns_none_on_a_forced_go() -> None:
    mine = ["K", "Q"]
    assert _exact().peg(mine, ["9", "K", "5"], 29, mine + ["9", "5"], 2) is None


def test_exact_pegger_solo_endgame_takes_the_fifteen_first() -> None:
    # opponent out of cards: playing the 4 first makes fifteen for 2, then the
    # ace and the last-card point (3 total); leading the ace forfeits the
    # fifteen (1 total)
    mine = ["A", "4"]
    assert _exact().peg(mine, ["5", "6"], 11, mine + ["5", "6"], 0) == "4"
