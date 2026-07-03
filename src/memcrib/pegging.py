from collections.abc import Callable

from memcrib.cards import INDEX_DICT, VALUE_DICT


def peg_points(pile: list[str], count: int) -> int:
    """Points scored by the card just added to ``pile`` (the ranks played since
    the last reset), where ``count`` is the new running total: 15/31 for 2,
    pairs (2/6/12 for 2/3/4 of a kind), and the longest trailing run of 3+.
    """
    pts = 0
    if count in (15, 31):
        pts += 2

    # pairs: trailing equal ranks (>= 2 of a kind)
    n = len(pile)
    last = pile[-1]
    same = 1
    i = n - 2
    while i >= 0 and pile[i] == last:
        same += 1
        i -= 1
    if same == 2:
        pts += 2
    elif same == 3:
        pts += 6
    elif same == 4:
        pts += 12

    # runs: the longest trailing window that is a run. walk backward once,
    # growing the window: it is a run iff its ranks are distinct and its
    # rank span equals its length - 1 (no sorting needed). a duplicate rank
    # ends the walk, since every longer trailing window contains it too.
    if n >= 3:
        lo = hi = INDEX_DICT[last]
        seen = {lo}
        best = 0
        for j in range(n - 2, -1, -1):
            idx = INDEX_DICT[pile[j]]
            if idx in seen:
                break
            seen.add(idx)
            if idx < lo:
                lo = idx
            elif idx > hi:
                hi = idx
            length = n - j
            if length >= 3 and hi - lo == length - 1:
                best = length
        pts += best

    return pts


# the pegging tiebreaker vocabulary: each pref maps a candidate card (with the
# player's remaining hand, the current pile, and the running count) to a sortable
# value
def _under5(card: str, hand: list[str], pile: list[str], count: int) -> float:
    return 0.0 if count + VALUE_DICT[card] < 5 else 1.0


def _avoid_trap(card: str, hand: list[str], pile: list[str], count: int) -> float:
    return 1.0 if count + VALUE_DICT[card] in (5, 10, 21) else 0.0


def _no_pair(card: str, hand: list[str], pile: list[str], count: int) -> float:
    return 1.0 if (pile and pile[-1] == card) else 0.0


def _not_five(card: str, hand: list[str], pile: list[str], count: int) -> float:
    return 1.0 if card == "5" else 0.0


def _from_pair(card: str, hand: list[str], pile: list[str], count: int) -> float:
    return 0.0 if hand.count(card) >= 2 else 1.0


def _ten_card(card: str, hand: list[str], pile: list[str], count: int) -> float:
    return 0.0 if VALUE_DICT[card] == 10 else 1.0


def _highest(card: str, hand: list[str], pile: list[str], count: int) -> float:
    return float(-INDEX_DICT[card])


# two ordered sheets, by position only. pegging is nearly role-symmetric, so the
# dealer and pone share both: LEAD opens a series (count 0), FOLLOW continues one
# (count > 0). measured at ~0.03 pts/game and win-rate-neutral vs the old 3-sheet
# {dealer, pone-lead, pone-follow} split (search confirmed no single-list works,
# but lead/follow does).
PegPref = Callable[[str, list[str], list[str], int], float]
LEAD: list[tuple[str, PegPref]] = [
    ("Not a five", _not_five),
    ("From a pair", _from_pair),
    ("Leave the count under 5", _under5),
    ("A ten-card", _ten_card),
    ("Highest rank", _highest),
]
FOLLOW: list[tuple[str, PegPref]] = [
    ("Leave the count under 5", _under5),
    ("Don't leave the count at 5/10/21", _avoid_trap),
    ("Don't make a pair", _no_pair),
    ("From a pair", _from_pair),
    ("Highest rank", _highest),
]


def _key(
    sheet: list[tuple[str, PegPref]],
    card: str,
    hand: list[str],
    pile: list[str],
    count: int,
) -> tuple[float, ...]:
    return tuple(fn(card, hand, pile, count) for _, fn in sheet)


def sheet_for(count: int) -> list[tuple[str, PegPref]]:
    """The play sheet that applies, by position only: LEAD when opening a series
    (count 0), FOLLOW otherwise -- the same for dealer and pone."""
    return LEAD if count == 0 else FOLLOW


def point_candidates(
    hand: list[str], pile: list[str], count: int
) -> tuple[list[str], int] | None:
    """The universal rule: the legal plays tied for the most immediate points
    (15/31/pair/run), with that score. ``None`` when nothing can be played
    without passing 31 -- a forced "go"."""
    legal = [card for card in hand if count + VALUE_DICT[card] <= 31]
    if not legal:
        return None
    scored = [
        (peg_points(pile + [card], count + VALUE_DICT[card]), card) for card in legal
    ]
    best = max(points for points, _ in scored)
    return [card for points, card in scored if points == best], best


def play(hand: list[str], pile: list[str], count: int) -> str | None:
    """Choose which card to play from your remaining ``hand``: take the most
    immediate points (15/31/pair/run); ties are settled by an ordered
    tiebreaker (selected by position -- lead vs follow). Returns ``None`` when no
    card can be played without passing 31 -- i.e. you must say "go". operates on
    ranks only (e.g. "5", "T"); input is case-insensitive and the returned rank
    is uppercased.
    """
    hand = [c.upper() for c in hand]
    pile = [c.upper() for c in pile]
    pc = point_candidates(hand, pile, count)
    if pc is None:
        return None  # nothing playable -> "go"
    candidates, _ = pc
    sheet = sheet_for(count)
    return min(candidates, key=lambda c: _key(sheet, c, hand, pile, count))
