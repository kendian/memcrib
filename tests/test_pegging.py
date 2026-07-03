import pytest

from memcrib.pegging import peg_points, play


@pytest.mark.parametrize(
    "pile, count, expected",
    [
        (["7", "8"], 15, 2),  # fifteen for 2
        (["5", "5"], 10, 2),  # pair
        (["5", "5", "5"], 15, 8),  # 15 (2) + three of a kind (6)
        (["4", "5", "6"], 15, 5),  # run of 3 (3) + fifteen (2)
        (["A", "2", "3"], 6, 3),  # run of 3
        (["6", "7", "8", "9"], 30, 4),  # run of 4
        (["T", "5"], 15, 2),  # fifteen, no pair/run
        (["8", "9"], 17, 0),  # nothing
    ],
)
def test_peg_points(pile: list[str], count: int, expected: int) -> None:
    assert peg_points(pile, count) == expected


def test_play_takes_the_scoring_card() -> None:
    # at a running count of 10, the 5 makes fifteen for 2; the 6 scores nothing
    assert play(["5", "6"], ["T"], 10) == "5"


def test_play_accepts_lowercase_input() -> None:
    # input is case-insensitive; the returned rank is uppercased
    assert play(["5", "6"], ["t"], 10) == "5"
    assert play(["t", "3"], ["5"], 5) == "T"


def test_play_avoids_leaving_a_trap_count() -> None:
    # neither card scores; the 8 would leave the count at 10 (a trap an opponent
    # punishes with a ten-card), the K leaves 12 -- so play the K
    assert play(["8", "K"], ["2"], 2) == "K"


def test_play_leads_low_under_five() -> None:
    # opening lead, nothing scores: prefer to leave the count under 5
    assert play(["3", "T", "K"], [], 0) == "3"


def test_play_filters_unplayable_cards() -> None:
    # at a count of 30 the K (10) would pass 31, so only the A is playable
    assert play(["A", "K"], ["9"], 30) == "A"


def test_play_says_go_when_nothing_fits() -> None:
    # at a count of 30 neither card can be played without passing 31 -> "go"
    assert play(["7", "8"], ["9"], 30) is None


def test_lead_avoids_a_five() -> None:
    # opening lead: never lead a 5 when another card is available
    assert play(["5", "3", "T"], [], 0) == "3"


def test_lead_from_a_pair() -> None:
    # opening lead: lead one of a pair (sets the trips trap), not the low 2
    assert play(["8", "8", "2", "K"], [], 0) == "8"


def test_lead_takes_highest_low_card() -> None:
    # leading, no 5, no pair: 2 and 4 are both under 5 -> lead the higher, the 4
    assert play(["2", "4", "8", "K"], [], 0) == "4"


def test_follow_takes_fifteen_over_pair() -> None:
    # count 10, pile [T]: the 5 makes fifteen and the T pairs (both +2); take the 5
    assert play(["5", "6", "T", "J"], ["T"], 10) == "5"


def test_lead_plays_from_a_pair() -> None:
    # leading a pair of 8s (with a 9 and K): lead from the pair to set the trap
    assert play(["8", "8", "9", "K"], [], 0) == "8"
