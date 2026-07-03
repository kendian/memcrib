import itertools
import random

import pytest

from memcrib.cards import DECK
from memcrib.ref import schell
from memcrib.score import score_hand

_HANDS = [
    ["5H", "6S", "7D", "8C", "TH", "KS"],
    ["AH", "2S", "3D", "4C", "5H", "6S"],
    ["5H", "5S", "5D", "5C", "TH", "KS"],
    ["JH", "QS", "KD", "TC", "9H", "8S"],
    ["AH", "AS", "2D", "2C", "3H", "3S"],
    ["7H", "8S", "8D", "7C", "9H", "6S"],
]


@pytest.mark.parametrize("hand", _HANDS)
@pytest.mark.parametrize("is_dealer", [True, False])
def test_discard_partitions_the_hand(hand: list[str], is_dealer: bool) -> None:
    keep, toss = schell.discard(hand, is_dealer)
    assert len(keep) == 4
    assert len(toss) == 2
    assert sorted(keep + toss) == sorted(hand)


@pytest.mark.parametrize("hand", _HANDS)
@pytest.mark.parametrize("is_dealer", [True, False])
def test_discard_is_deterministic(hand: list[str], is_dealer: bool) -> None:
    assert schell.discard(hand, is_dealer) == schell.discard(hand, is_dealer)


@pytest.mark.parametrize("hand", _HANDS)
@pytest.mark.parametrize("is_dealer", [True, False])
def test_discard_maximizes_the_schell_objective(
    hand: list[str], is_dealer: bool
) -> None:
    # the chosen discard's total must beat (or tie) every other discard's total
    keep, toss = schell.discard(hand, is_dealer)
    best = schell.discard_total(keep, toss, is_dealer)
    for alt in itertools.combinations(hand, 2):
        k = [c for c in hand if c not in alt]
        assert schell.discard_total(k, list(alt), is_dealer) <= best + 1e-9


def test_discard_ev_matches_the_schell_table() -> None:
    # 5-5 is the strongest crib pair -> the peak of both tables
    dealer, pone = schell.discard_ev(["5H", "5S"])
    assert dealer == schell.DISCARD_TABLE_DEALER[4][4]
    assert pone == schell.DISCARD_TABLE_PONE[4][4]


def test_discard_ev_is_order_independent() -> None:
    assert schell.discard_ev(["KS", "5H"]) == schell.discard_ev(["5H", "KS"])


def _hand_ev_direct(keep: list[str], toss: list[str]) -> float:
    # the pre-decomposition definition: average over the 46 legal cuts
    played = set(keep + toss)
    scores = [score_hand(keep, cut) for cut in DECK if cut not in played]
    assert len(scores) == 46
    return sum(scores) / 46


def test_hand_ev_decomposition_matches_direct() -> None:
    # the cached 48-cut decomposition must equal the direct 46-cut average
    # exactly (integer sums, so bit-for-bit)
    rng = random.Random(0)
    for _ in range(200):
        hand = rng.sample(DECK, 6)
        keep, toss = hand[:4], hand[4:]
        assert schell.hand_ev(keep, toss) == _hand_ev_direct(keep, toss)


def test_hand_ev_flush_keep_matches_direct() -> None:
    # suit-heavy keeps exercise the flush and nobs branches of the cached sum
    keep, toss = ["2H", "5H", "JH", "KH"], ["3S", "4D"]
    assert schell.hand_ev(keep, toss) == _hand_ev_direct(keep, toss)
    # a suit-isomorphic keep must reuse the class but stay exact
    keep_s = ["2S", "5S", "JS", "KS"]
    assert schell.hand_ev(keep_s, toss) == _hand_ev_direct(keep_s, toss)


@pytest.mark.parametrize("hand", _HANDS)
def test_dealer_total_exceeds_pone_total_for_same_discard(hand: list[str]) -> None:
    # crib EV is added for the dealer, subtracted for the pone, and is positive,
    # so the same discard is always worth strictly more to the dealer.
    keep, toss = hand[:4], hand[4:]
    assert schell.discard_total(keep, toss, True) > schell.discard_total(
        keep, toss, False
    )
