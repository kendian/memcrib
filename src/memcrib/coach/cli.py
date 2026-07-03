"""memcrib-coach: practice applying the memcrib sheet. Each random discard or
pegging prompt you answer is graded against memcrib, telling you whether you
followed it and -- if not -- which rule or tiebreaker preference you missed.
"""

import argparse
import random

from memcrib.cards import DECK, RANKS, VALUE_DICT
from memcrib.coach import grade, render


def _parse_discard(raw: str, hand: list[str]) -> list[str] | None:
    """parse two cards (e.g. '5h qd' or '5h-qd') and confirm they're in hand."""
    toks = [t.strip().upper() for t in raw.replace("-", " ").split()]
    toks = [("T" + t[2:]) if t.startswith("10") else t for t in toks]
    if len(toks) != 2:
        return None
    pool = list(hand)
    out = []
    for t in toks:
        match = next((c for c in pool if c.upper() == t), None)
        if match is None:
            return None
        pool.remove(match)
        out.append(match)
    return out


def drill_discard(rng: random.Random, force_dealer: bool | None) -> bool:
    hand = rng.sample(DECK, 6)
    is_dealer = force_dealer if force_dealer is not None else rng.choice([True, False])
    role = "Dealer" if is_dealer else "Pone"
    print(f"\nDISCARD | {role}   hand: {render.show(render.by_rank(hand))}")
    raw = input("  Discard two cards: ").strip()
    if raw.lower() in ("q", "quit"):
        return False
    d = grade.discard_steps(hand, is_dealer)
    if raw == "":
        print(f"  {render.discard_result(d, None)}\n")
        print(render.box(render.render(d)))
        return True
    toss = _parse_discard(raw, hand)
    if toss is None:
        print("  ? couldn't parse two cards from your hand — try again")
        return True
    print(f"  {render.discard_result(d, toss)}")
    print(render.box(render.render(d)))
    return True


def _peg_state(rng: random.Random, position: str | None):
    """build a random pegging state with >= 2 legal plays so a decision matters,
    honoring a forced position: 'lead' (count 0), 'follow' (count > 0), or None
    (either)."""
    for _ in range(200):
        hand = [rng.choice(RANKS) for _ in range(rng.randint(2, 4))]
        if position == "lead" or (position is None and rng.random() < 0.4):
            pile, count = [], 0
        else:
            pile = [rng.choice(RANKS) for _ in range(rng.randint(1, 3))]
            count = sum(VALUE_DICT[r] for r in pile)
            if count > 28:
                continue
        legal = [c for c in hand if count + VALUE_DICT[c] <= 31]
        if len(legal) >= 2:
            return hand, pile, count
    return (["6", "7"], ["5"], 5) if position == "follow" else (["6", "7"], [], 0)


def drill_peg(rng: random.Random, position: str | None) -> bool:
    hand, pile, count = _peg_state(rng, position)
    role = "lead" if count == 0 else "follow"
    pile_s = render.show(pile) if pile else "(empty — you lead)"
    print(
        f"\nPEG | {role}   pile: {pile_s}   count: {count}   your cards: {render.show(render.by_rank(hand))}"
    )
    raw = input("  Play a card: ").strip().upper()
    if raw.lower() in ("q", "quit"):
        return False
    d = grade.play_steps(hand, pile, count)
    if raw == "":
        if d is None:
            print("  (go — no play)")
        else:
            print(f"  {render.play_result(d, None)}\n")
            print(render.box(render.render(d)))
        return True
    card = "T" if raw.startswith("10") else raw[:1]
    if card not in hand or count + VALUE_DICT[card] > 31:
        print("  ? not a legal card in your hand — try again")
        return True
    assert d is not None  # a legal card exists, so there's a decision
    print(f"  {render.play_result(d, card)}")
    print(render.box(render.render(d)))
    return True


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--drill",
        choices=["discard", "peg", "both"],
        default="both",
        help="which decisions to drill (default: both)",
    )
    p.add_argument(
        "--role",
        choices=["dealer", "pone", "both"],
        default="both",
        help="which role to drill (discard only)",
    )
    p.add_argument(
        "--position",
        choices=["lead", "follow", "both"],
        default="both",
        help="which pegging position to drill (peg only)",
    )
    p.add_argument("--seed", type=int, default=None, help="fixed deal sequence")
    args = p.parse_args()
    rng = random.Random(args.seed)
    force_dealer = {"dealer": True, "pone": False, "both": None}[args.role]
    position = None if args.position == "both" else args.position

    while True:
        which = args.drill if args.drill != "both" else rng.choice(["discard", "peg"])
        try:
            keep_going = (
                drill_discard(rng, force_dealer)
                if which == "discard"
                else drill_peg(rng, position)
            )
        except (EOFError, KeyboardInterrupt):
            keep_going = False
        if not keep_going:
            break
    print("\nbye")


if __name__ == "__main__":
    main()
