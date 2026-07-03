import pytest

from memcrib.discard import discard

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
    keep, toss = discard(hand, is_dealer)
    assert len(keep) == 4
    assert len(toss) == 2
    assert sorted(keep + toss) == sorted(hand)


@pytest.mark.parametrize("hand", _HANDS)
@pytest.mark.parametrize("is_dealer", [True, False])
def test_discard_is_deterministic(hand: list[str], is_dealer: bool) -> None:
    assert discard(hand, is_dealer) == discard(hand, is_dealer)


def test_discard_accepts_lowercase_input() -> None:
    # input is case-insensitive; the returned cards are uppercased
    upper = discard(["5H", "6S", "7D", "8C", "TH", "KS"], is_dealer=True)
    assert discard(["5h", "6s", "7d", "8c", "th", "ks"], is_dealer=True) == upper


def test_dealer_worked_example_discards_5_and_king() -> None:
    # the README worked example: dealer 5 6 7 8 T K. both 5-T and 5-K make a
    # fifteen for the crib at a 1-point cost; the tiebreaker gives the most
    # disconnected pair, so the discard is 5-K.
    keep, toss = discard(["5H", "6S", "7D", "8C", "TH", "KS"], is_dealer=True)
    assert {c[:1] for c in toss} == {"5", "K"}
    assert sorted(keep) == ["6S", "7D", "8C", "TH"]
