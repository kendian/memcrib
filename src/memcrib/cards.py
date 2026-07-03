# a card is a two-character string: a rank followed by a suit, e.g. "5H". the
# discard and pegging rules depend only on rank; suits matter solely for flush
# and nobs scoring.

RANKS: list[str] = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "T", "J", "Q", "K"]
VALUES: list[int] = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10]
SUITS = ["S", "H", "D", "C"]
DECK = [rank + suit for rank in RANKS for suit in SUITS]

# rank -> position (A=0 .. K=12), used for ordering and runs
INDEX_DICT: dict[str, int] = dict(zip(RANKS, range(len(RANKS))))

# rank -> counting value (face cards = 10)
VALUE_DICT: dict[str, int] = dict(zip(RANKS, VALUES))
