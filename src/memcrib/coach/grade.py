"""the coach's decision model: compute memcrib's discard / pegging decision as
structured data (which rule fired, which tiebreakers narrowed, the pick), and
judge a player's move against it. pure logic -- no display (see render.py).
"""

from collections.abc import Callable
from dataclasses import dataclass

from memcrib import discard as D
from memcrib import pegging as P


def _r(card: str) -> str:
    return card[:1]


# a decision step is a (name, applied?) pair: a rule that fired / was passed over,
# or a tiebreaker that narrowed the field / was a no-op.
Step = tuple[str, bool]


def _rule_steps(fired, rules) -> list[Step]:
    """the rules in order: (name, False) for each passed over, (name, True) for
    the one that fires; rules after it are never reached, so we stop there."""
    out: list[Step] = []
    for rule in rules:
        out.append((rule.name, rule is fired))
        if rule is fired:
            break
    return out


def _tiebreak_steps(
    prefs: list[tuple[str, Callable]], cands: list, ident: Callable
) -> list[Step]:
    """walk the ordered prefs over the shrinking leader set: (name, True) for each
    pref that narrows it, (name, False) for each no-op, stopping once the leaders
    are a single distinct answer (``ident``). [] when no tiebreak is needed."""
    if len({ident(c) for c in cands}) <= 1:
        return []
    leaders = list(cands)
    steps: list[Step] = []
    for name, fn in prefs:
        best = min(fn(c) for c in leaders)
        narrowed = [c for c in leaders if fn(c) == best]
        if len(narrowed) < len(leaders):
            steps.append((name, True))
            leaders = narrowed
            if len({ident(c) for c in leaders}) <= 1:
                break
        else:
            steps.append((name, False))
    return steps


# --------------------------------------------------------------------------- #
# discard
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class DiscardDecision:
    """memcrib's discard decision as data: the role, the rules tested (with which
    fired), the firing ``Rule``, the tiebreakers tried (with which narrowed; empty
    when none were needed), and the chosen toss."""

    role: str
    rules: list[Step]
    fired_rule: "D.Rule"
    tiebreakers: list[Step]
    pick: list[str]
    optima: frozenset[frozenset[str]]  # all discards the sheet can't tell apart
    max_value: int  # score of the best 4-card keep (the loss-0 baseline)

    def is_correct(self, your_toss: list[str]) -> bool:
        # any discard the sheet ranks equal to the pick counts (e.g. the other of
        # two equivalent queens) -- the displayed pick is just the canonical one.
        return frozenset(your_toss) in self.optima


def discard_steps(hand: list[str], is_dealer: bool) -> DiscardDecision:
    """memcrib's full discard decision for a 6-card hand."""
    rules = D.DEALER_RULES if is_dealer else D.PONE_RULES
    fired, cands, pick = D.solve(hand, is_dealer)
    # discards the sheet can't distinguish from the pick (same tiebreak key, e.g.
    # suit-equivalent twins): grading accepts any of them.
    pick_key = D.tiebreak_key(pick)
    optima = frozenset(
        frozenset(c.toss) for c in cands if D.tiebreak_key(c) == pick_key
    )
    prefs = [
        (name, (lambda c, fn=fn: fn(c.low, c.high, c.loss)))
        for name, fn in D.TIEBREAKERS
    ]
    return DiscardDecision(
        role="Dealer" if is_dealer else "Pone",
        rules=_rule_steps(fired, rules),
        fired_rule=fired,
        tiebreakers=_tiebreak_steps(prefs, cands, lambda c: (c.low, c.high)),
        pick=pick.toss,
        optima=optima,
        max_value=pick.score + pick.loss,  # every loss is measured from the best keep
    )


def is_correct_discard(your_toss: list[str], hand: list[str], is_dealer: bool) -> bool:
    """did your 2-card discard match memcrib's?"""
    return discard_steps(hand, is_dealer).is_correct(your_toss)


# --------------------------------------------------------------------------- #
# pegging
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class PlayDecision:
    """memcrib's pegging decision as data: the role, the universal max-points
    rule, the tiebreakers tried (with which narrowed; empty when none were
    needed), the chosen card, and the immediate points it scores."""

    role: str
    rules: list[Step]
    tiebreakers: list[Step]
    pick: str
    points: int

    def is_correct(self, your_card: str) -> bool:
        return _r(your_card) == self.pick


def play_steps(hand: list[str], pile: list[str], count: int) -> PlayDecision | None:
    """memcrib's full pegging decision for a state; None on a forced go. The sheet
    is selected by position (lead vs follow)."""
    pc = P.point_candidates(hand, pile, count)
    if pc is None:
        return None
    cands, best = pc
    pick = P.play(hand, pile, count)
    assert pick is not None  # a legal play exists, so play() can't be a "go"
    sheet = P.sheet_for(count)
    prefs = [(name, (lambda c, fn=fn: fn(c, hand, pile, count))) for name, fn in sheet]
    return PlayDecision(
        role="Lead" if count == 0 else "Follow",
        rules=[("Play for the most immediate points", True)],
        tiebreakers=_tiebreak_steps(prefs, cands, lambda c: c),
        pick=pick,
        points=best,
    )


def is_correct_play(
    your_card: str, hand: list[str], pile: list[str], count: int
) -> bool:
    """did your pegging card match memcrib's?"""
    s = play_steps(hand, pile, count)
    return s is not None and s.is_correct(your_card)
