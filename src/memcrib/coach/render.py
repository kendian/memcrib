"""presentation for the coach: unicode card display, the rendered decision
chain, the result headline, and the box frame. pure formatting -- no I/O and no
decision logic (see grade.py); turns a Decision into strings for the CLI.
"""

from memcrib.cards import INDEX_DICT
from memcrib.coach.grade import DiscardDecision, PlayDecision, Step


def show_rank(rank: str) -> str:
    return "10" if rank == "T" else rank


def show_card(card: str) -> str:
    """a card for display: a ten shows as '10' ('TD' -> '10D', bare 'T' -> '10');
    every other card is unchanged (e.g. '5H')."""
    return show_rank(card[0]) + (card[1] if len(card) > 1 else "")


def show(cards) -> str:
    return " ".join(show_card(c) for c in cards)


def fmt(cards) -> str:
    return "-".join(show_card(c) for c in cards)


def by_rank(cards: list[str]) -> list[str]:
    return sorted(cards, key=lambda c: INDEX_DICT[c[:1].upper()])


def _marks(steps: list[Step]) -> list[str]:
    return [f"{'✓' if applied else '✗'} {name}" for name, applied in steps]


def render(d: DiscardDecision | PlayDecision) -> str:
    """the decision chain: the titled rules then tiebreakers sections ('None' when
    no tiebreak was needed)."""
    if isinstance(d, DiscardDecision):
        title = f"Discard: {d.role} (max value {d.max_value})"
    else:
        title = f"Pegging: {d.role}"
    return "\n".join(
        [
            title,
            "",
            "Rules",
            *_marks(d.rules),
            "",
            "Tiebreakers",
            *(_marks(d.tiebreakers) or ["None"]),
        ]
    )


def box(text: str) -> str:
    """frame a block of text in a unicode box, indented two spaces."""
    lines = text.strip().split("\n")
    width = max(len(line) for line in lines)
    out = ["  ┌" + "─" * (width + 2) + "┐"]
    out += [f"  │ {line.ljust(width)} │" for line in lines]
    out += ["  └" + "─" * (width + 2) + "┘"]
    return "\n".join(out)


def discard_result(d: DiscardDecision, your_toss: list[str] | None) -> str:
    """the headline: a reveal line when ``your_toss`` is None, else a graded
    verdict comparing your discard to memcrib's."""
    if your_toss is None:
        return f"memcrib discards {show(d.pick)}"
    verdict = "CORRECT" if d.is_correct(your_toss) else "INCORRECT"
    return f"{verdict}: memcrib discards {fmt(d.pick)}"


def play_result(d: PlayDecision, your_card: str | None) -> str:
    """the headline: a reveal line when ``your_card`` is None, else a graded
    verdict comparing your play to memcrib's."""
    if your_card is None:
        return f"memcrib plays {show_card(d.pick)}"
    correct = d.is_correct(your_card)
    verdict = "CORRECT" if correct else "INCORRECT"
    scoring = f" for {d.points}" if (correct and d.points) else ""
    return f"{verdict}: memcrib plays {show_card(d.pick)}{scoring}"
