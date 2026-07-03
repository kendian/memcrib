import random

from memcrib.cards import VALUE_DICT
from memcrib.ref.bayesian import (
    BayesianPegger,
    as_decider,
    base_play,
    bayesian_peg_decide,
    simulate_pegging,
)


def _pegger() -> BayesianPegger:
    return BayesianPegger(n_samples=8, rng=random.Random(0))


def test_peg_returns_a_legal_card() -> None:
    mine = ["A", "5", "8", "K"]
    seen = mine + ["7", "9", "2"]
    card = _pegger().peg(mine, ["7"], 7, seen, 3)
    assert card in mine
    assert 7 + VALUE_DICT[card] <= 31


def test_peg_is_deterministic_for_a_fixed_seed() -> None:
    mine = ["3", "7", "9", "T"]
    args = (mine, ["6"], 6, mine + ["6"], 4)
    a = BayesianPegger(n_samples=8, rng=random.Random(42)).peg(*args)
    b = BayesianPegger(n_samples=8, rng=random.Random(42)).peg(*args)
    assert a == b


def test_peg_returns_none_on_a_forced_go() -> None:
    # at count 29 neither the K nor the Q can be played without passing 31
    mine = ["K", "Q"]
    assert _pegger().peg(mine, ["9", "K", "5"], 29, mine + ["9", "5"], 2) is None


def test_peg_is_forced_when_only_one_card_is_legal() -> None:
    # at count 29 only an A or 2 can be played without busting 31
    mine = ["2", "K", "Q"]
    card = _pegger().peg(mine, ["9", "K", "5"], 29, mine, 2)
    assert card == "2"


def test_bayesian_peg_decide_returns_the_single_legal_card() -> None:
    chosen = bayesian_peg_decide(["7"], [], 0, ["7"], 0, [], rng=random.Random(0))
    assert chosen == "7"


def test_base_policy_takes_the_most_immediate_points() -> None:
    # count 5: the T makes fifteen (+2), the 3 scores nothing
    assert base_play(["T", "3"], ["5"], 5) == "T"


def test_base_policy_is_deterministic() -> None:
    state = (["A", "2", "8", "K"], ["6"], 6)
    assert base_play(*state) == base_play(*state)


def test_simulate_pegging_is_deterministic_and_nonnegative() -> None:
    dec = as_decider(base_play)
    a_hand, b_hand = ["5", "6", "7", "8"], ["9", "T", "J", "Q"]
    a1, b1 = simulate_pegging(a_hand, b_hand, dec, dec)
    a2, b2 = simulate_pegging(a_hand, b_hand, dec, dec)
    assert (a1, b1) == (a2, b2)
    assert a1 >= 0 and b1 >= 0


def test_higher_n_samples_still_returns_a_legal_card() -> None:
    mine = ["4", "5", "6", "7"]
    seen = mine + ["8"]
    card = BayesianPegger(n_samples=32, rng=random.Random(1)).peg(
        mine, ["8"], 8, seen, 4
    )
    assert card in mine
