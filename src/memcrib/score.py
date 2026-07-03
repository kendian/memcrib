import itertools

from memcrib.cards import INDEX_DICT, VALUE_DICT


def is_run(ranks: list[str]) -> bool:
    """Return True if the given ranks form a consecutive run, else False."""
    a = sorted(INDEX_DICT[x] for x in ranks)
    b = list(range(a[0], a[0] + len(a)))
    return a == b


def score_hand(hand: list[str], cut: str | None, is_crib: bool = False) -> int:
    """Show-score a hand (plus optional cut card). cut=None scores the 4-card
    hand alone, which is what the discard loss/tiebreak needs. is_crib affects
    only flush scoring (a 4-card flush does not count in the crib)
    """
    total = [x.upper() for x in hand]
    if cut:
        total = total + [cut.upper()]

    ranks = [x[:1] for x in total]
    suits = [x[1:] for x in total]

    combos: dict[int, list[tuple[int, ...]]] = {}
    for i in range(2, len(total) + 1):
        combos[i] = list(itertools.combinations(range(len(total)), i))

    score = 0

    # 15s
    for i in range(2, len(total) + 1):
        for combo in combos[i]:
            if sum(VALUE_DICT[ranks[x]] for x in combo) == 15:
                score += 2

    # pairs
    for combo in combos[2]:
        if ranks[combo[0]] == ranks[combo[1]]:
            score += 2

    # runs: count the longest, skipping any run that is a subset of a longer one
    seen: list[tuple[int, ...]] = []
    for i in range(len(total), 2, -1):
        for combo in combos[i]:
            if is_run([ranks[x] for x in combo]):
                if not any(set(combo) < set(r) for r in seen):
                    score += i
                    seen.append(combo)

    # flushes
    if suits.count(suits[0]) == 5:
        score += 5
    elif suits[:4].count(suits[0]) == 4 and not is_crib:
        score += 4

    # nobs
    if cut:
        for i in range(0, 4):
            if ranks[i] == "J" and suits[i] == suits[4]:
                score += 1
                break

    return score
