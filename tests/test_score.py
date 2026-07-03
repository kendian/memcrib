import pytest

from memcrib.score import is_run, score_hand


@pytest.mark.parametrize(
    "ranks",
    [
        ["3", "A", "2"],
        ["K", "Q", "9", "J", "T"],
    ],
)
def test_is_run_true(ranks: list[str]) -> None:
    assert is_run(ranks)


def test_is_run_false() -> None:
    assert not is_run(["5", "7"])


@pytest.mark.parametrize(
    "hand, cut, expected",
    [
        (["5S", "5H", "5D", "JS"], "KS", 21),
        (["JD", "3C", "4H", "5H"], "5S", 12),
        (["9S", "8S", "7S", "6S"], "5H", 13),
        (["8D", "7D", "6D", "5D"], "4D", 14),
        (["AD", "KD", "3C", "QD"], "6D", 0),
        (["5S", "5D", "5C", "JH"], "5H", 29),  # the perfect 29 hand
        (["9S", "TD", "JC", "QH"], "KH", 5),
        (["TD", "JC", "QH", "QD"], "TH", 16),
    ],
)
def test_score_hand_with_cut(hand: list[str], cut: str, expected: int) -> None:
    assert score_hand(hand, cut) == expected


@pytest.mark.parametrize(
    "hand, cut, expected",
    [
        (["AS", "2D", "3H", "JS"], "4S", 9),
        # a 4-card flush does NOT score in the crib
        (["9S", "8S", "7S", "6S"], "5H", 9),
    ],
)
def test_score_crib(hand: list[str], cut: str, expected: int) -> None:
    assert score_hand(hand, cut, is_crib=True) == expected


@pytest.mark.parametrize(
    "hand, expected",
    [
        (["AD", "KD", "3C", "QD"], 0),
        (["5S", "5D", "5C", "5H"], 20),  # six pairs (12) + four 15s (8)
        (["8D", "7D", "6D", "5D"], 10),  # run of 4 (4) + flush of 4 (4) + 7+8 (2)
    ],
)
def test_score_hand_only(hand: list[str], expected: int) -> None:
    assert score_hand(hand, None) == expected
