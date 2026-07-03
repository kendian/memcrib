import random

from memcrib import discard, pegging
from memcrib.cards import DECK, RANKS, VALUE_DICT
from memcrib.coach import grade, render


def test_discard_pick_matches_sheet():
    """the coach's decision pick must always equal the actual sheet decision."""
    rng = random.Random(0)
    for _ in range(800):
        hand = rng.sample(DECK, 6)
        for is_dealer in (True, False):
            pick = grade.discard_steps(hand, is_dealer).pick
            _, sheet_toss = discard.discard(hand, is_dealer)
            assert frozenset(pick) == frozenset(sheet_toss)


def test_play_pick_matches_sheet():
    rng = random.Random(1)
    for _ in range(2000):
        hand = [rng.choice(RANKS) for _ in range(rng.randint(1, 4))]
        pile = [rng.choice(RANKS) for _ in range(rng.randint(0, 4))]
        count = sum(VALUE_DICT[r] for r in pile) % 32
        if not [c for c in hand if count + VALUE_DICT[c] <= 31]:
            continue
        s = grade.play_steps(hand, pile, count)
        assert s is not None and s.pick == pegging.play(hand, pile, count)


def test_is_correct_discard_judges_the_pick():
    hand = ["5H", "5S", "6D", "7C", "8H", "9S"]  # dealer cribs the 5-5
    assert grade.is_correct_discard(["5H", "5S"], hand, True)
    assert not grade.is_correct_discard(["6D", "9S"], hand, True)


def test_is_correct_discard_accepts_suit_equivalent_twin():
    # two queens: discarding 3-Q♥ vs 3-Q♦ keeps the same {5,6,7,Q} -> equivalent
    hand = ["3C", "5D", "6C", "7S", "QD", "QH"]
    d = grade.discard_steps(hand, False)
    assert d.is_correct(["3C", "QD"])  # the canonical pick
    assert d.is_correct(["3C", "QH"])  # the indistinguishable twin
    assert not d.is_correct(["5D", "6C"])  # a genuinely different discard


def test_discard_steps_fired_rule_and_no_tiebreak():
    # only the 5-5 pair matches, fired by "Any pair"; no tiebreak needed
    d = grade.discard_steps(["5H", "5S", "6D", "7C", "8H", "9S"], True)
    assert d.role == "Dealer"
    assert d.fired_rule.name.startswith("Any pair")
    assert frozenset(d.pick) == frozenset(["5H", "5S"])
    # the rules tested end on the one that fired, and only it is marked applied
    assert d.rules[-1] == (d.fired_rule.name, True)
    assert all(not applied for _, applied in d.rules[:-1])
    assert d.tiebreakers == []  # rendered as "None"


def test_discard_steps_tiebreaker_decides():
    # 10-A and 2-10 both match the pone ten-card rule; a tiebreaker must decide
    d = grade.discard_steps(["9D", "2D", "6C", "TH", "AC", "9S"], False)
    assert d.tiebreakers, "a tiebreak was needed here"
    # the last applied step narrows to the pick
    assert d.tiebreakers[-1][1] is True
    applied = [name for name, ok in d.tiebreakers if ok]
    assert "Most disconnected cards (largest gap)" in applied


def test_play_steps_marks_narrowing_tiebreakers():
    # pone lead, all three cards score 0 -> tiebreakers decide; the ten-card wins
    s = grade.play_steps(["8", "9", "T"], [], 0)
    assert s is not None
    assert s.role == "Lead"
    assert s.pick == "T" and s.points == 0
    assert ("Not a five", False) in s.tiebreakers  # a no-op pref
    assert ("A ten-card", True) in s.tiebreakers  # narrows to the pick


def test_is_correct_play_judges_the_pick():
    hand, pile, count = ["5", "5", "6", "7"], [], 0  # lead; memcrib leads 7
    assert grade.is_correct_play("7", hand, pile, count)
    assert not grade.is_correct_play("5", hand, pile, count)


def test_play_steps_take_most_points_leaves_no_tiebreak():
    # following a 7 at count 7: the 7 pairs for 2, so it's the lone max-points card
    s = grade.play_steps(["6", "7"], ["7"], 7)
    assert s is not None
    assert s.pick == "7" and s.points == 2
    assert s.tiebreakers == []  # max-points alone decides; no tiebreak


def test_play_steps_forced_go_is_none():
    # at count 29 with only a King/Queen, nothing is playable
    assert grade.play_steps(["K", "Q"], ["9", "K", "5"], 29) is None


def test_render_chain_lists_every_tested_rule():
    d = grade.discard_steps(["5H", "5S", "6D", "7C", "8H", "9S"], True)
    chain = render.render(d)
    assert chain.startswith("Discard: Dealer")
    for name, _ in d.rules:
        assert name in chain  # the chain is built from the decision's steps


def test_render_result_headlines():
    d = grade.discard_steps(["5H", "5S", "6D", "7C", "8H", "9S"], True)
    assert render.discard_result(d, ["6D", "7C"]).startswith("INCORRECT")
    assert render.discard_result(d, d.pick).startswith("CORRECT")
    assert render.discard_result(d, None).startswith("memcrib discards")
