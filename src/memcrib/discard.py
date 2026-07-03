from collections.abc import Callable
from dataclasses import dataclass
from itertools import combinations

from memcrib.cards import INDEX_DICT, VALUE_DICT
from memcrib.score import score_hand


def _idx(rank: str) -> int:
    return INDEX_DICT[rank]


def _val(rank: str) -> int:
    return VALUE_DICT[rank]


def _gap(a: str, b: str) -> int:
    return abs(_idx(a) - _idx(b))


@dataclass(frozen=True)
class Rule:
    """A discard rule: a memorable name, a shape predicate on the two discard
    ranks (sorted low->high), a hand-point loss budget, and an optional keep
    predicate on the kept ranks. It fires for a candidate discard iff the shape
    matches, the loss is within budget, and the keep predicate holds. Rules are
    applied first-match.
    """

    name: str
    shape: Callable[[str, str], bool]
    max_loss: int
    keep: Callable[[tuple[str, ...]], bool] | None = None

    def matches(self, low: str, high: str, keep: tuple[str, ...], loss: int) -> bool:
        if loss > self.max_loss or not self.shape(low, high):
            return False
        if self.keep is not None and not self.keep(keep):
            return False
        return True


# always matches
DEFAULT_RULE: Rule = Rule("Keep the max value", lambda a, b: True, 0)

# an ordered, first-match rule list per role. "losing <=N" is the hand-point
# cost each tolerates. dealer keeps its own crib in mind; pone defends
# the opponent's.
DEALER_RULES: list[Rule] = [
    Rule("Sum to 15, losing <= 1", lambda a, b: _val(a) + _val(b) == 15, 1),
    Rule("Any pair, losing <= 1", lambda a, b: a == b, 1),
    Rule("Sum to 5, losing <= 1", lambda a, b: _val(a) + _val(b) == 5, 1),
    Rule("Adjacent (gap 1), losing 0", lambda a, b: _gap(a, b) == 1, 0),
    Rule("Gap of 2, losing 0", lambda a, b: _gap(a, b) == 2, 0),
    Rule("Contains a 5, losing <= 2", lambda a, b: a == "5" or b == "5", 2),
    DEFAULT_RULE,
]
PONE_RULES: list[Rule] = [
    Rule("10-K, losing 0", lambda a, b: a == "T" and b == "K", 0),
    Rule("Q-K, losing 0", lambda a, b: a == "Q" and b == "K", 0),
    Rule(
        "A ten-card, but no 5, losing <= 1",
        lambda a, b: (_val(a) == 10 or _val(b) == 10) and a != "5" and b != "5",
        1,
    ),
    Rule(
        "Two non-5s (with at least one 5 in hand), losing <= 2",
        lambda a, b: a != "5" and b != "5",
        2,
        keep=lambda k: "5" in k,
    ),
    DEFAULT_RULE,
]

# discard tiebreakers: an ordered list of named preferences. each maps a
# candidate discard (low rank, high rank, hand-point loss) to a sortable tuple.
# the full key is the concatenation, so the order is the policy
TIEBREAKERS: list[tuple[str, Callable[[str, str, int], tuple[float, ...]]]] = [
    ("Keep the most points", lambda a, b, loss: (float(loss),)),
    ("Most disconnected cards (largest gap)", lambda a, b, loss: (float(-_gap(a, b)),)),
    ("Lowest low card", lambda a, b, loss: (float(_idx(a)), float(_idx(b)))),
]


@dataclass(frozen=True)
class Candidate:
    """One of the 15 keep/toss splits of a 6-card hand: the toss ranks sorted
    low->high, the kept ranks, the keep's score, and its loss vs the best keep.
    """

    keep: list[str]
    toss: list[str]
    low: str
    high: str
    keep_ranks: tuple[str, ...]
    score: int
    loss: int


def candidates(hand: list[str]) -> list[Candidate]:
    """All 15 keep/toss splits, with losses measured against the best keep."""
    items = []
    for combo in combinations(range(6), 2):
        toss = [hand[i] for i in combo]
        keep = [hand[k] for k in range(6) if k not in combo]
        low, high = sorted((toss[0][:1], toss[1][:1]), key=_idx)
        keep_ranks = tuple(sorted((c[:1] for c in keep), key=_idx))
        items.append((keep, toss, low, high, keep_ranks, score_hand(keep, None)))
    max_keep = max(it[5] for it in items)
    return [
        Candidate(keep, toss, low, high, kr, score, max_keep - score)
        for keep, toss, low, high, kr, score in items
    ]


def tiebreak_key(c: Candidate) -> tuple[float, ...]:
    """Rank a candidate discard, lower is better, by the ordered tiebreakers."""
    key: tuple[float, ...] = ()
    for _, fn in TIEBREAKERS:
        key += fn(c.low, c.high, c.loss)
    return key


def solve(hand: list[str], is_dealer: bool) -> tuple[Rule, list[Candidate], Candidate]:
    """The full decision for a 6-card hand: the firing rule, the candidates it
    matched, and the tiebroken pick. Input is case-insensitive and the returned
    cards are uppercased. The coach builds its step-by-step account from these
    same pieces, so this is the only decision path.
    """
    rules = DEALER_RULES if is_dealer else PONE_RULES
    cands = candidates([c.upper() for c in hand])
    for rule in rules:
        matched = [
            c for c in cands if rule.matches(c.low, c.high, c.keep_ranks, c.loss)
        ]
        if matched:
            return rule, matched, min(matched, key=tiebreak_key)
    raise AssertionError("terminal rule should always match")


def discard(hand: list[str], is_dealer: bool) -> tuple[list[str], list[str]]:
    """Choose (keep, discard) for a 6-card hand by the rules for the role.
    Cards are full, suit-aware strings like "5H"; input is case-insensitive
    and the returned cards are uppercased.
    """
    _, _, pick = solve(hand, is_dealer)
    return pick.keep, pick.toss
