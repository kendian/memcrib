# memcrib

Memcrib is a **memorable cribbage strategy** you can apply at the table which
[likely approaches](doc/ref.md) expert-level play.

The strategy was [found via a search](doc/search.md) across a vocabulary of
memorable rule shapes, plus an ordered list of memorable tiebreaker
preferences. The goal was to achieve the lowest "regret" (loss vs the
strongest available reference engine; see below), while still preserving easy
memorability. 

The memcrib strategy governs both discarding and pegging play, but the
structure is asymmetrical:
| Phase | Rules | Tiebreakers | Specialized by |
|---|---|---|---|
| Discard | split: dealer vs pone | shared | role (whose crib) |
| Pegging | shared | split: lead vs follow | position |

The strategy is completely deterministic:
- For any 6-card hand, it gives exactly one discard.
- For any pegging hand, and current pile count, it gives exactly one card (rank) to play.

## Discarding
```
RULES

   Dealer 

   1. Discard: sum to 15, losing <=1
   2. Discard: any pair, losing <=1
   3. Discard: sum to 5, losing <=1
   4. Discard: adjacent (gap 1), losing 0
   5. Discard: gap of 2, losing 0
   6. Discard: contains a 5, losing <=2
   7. Keep the max value

   Pone

   1. Discard: 10-K, losing 0
   2. Discard: Q-K, losing 0
   3. Discard: contains a ten-card (10/J/Q/K) but no 5, losing <=1
   4. Discard: two non-5s (with at least one 5 in hand), losing <=2
   5. Keep the max value

TIEBREAKERS

1. Keep the most points
2. Most disconnected (largest gap)
3. Lowest low card
```
### Steps
1. Compute the max value of all 4-card subsets of your 6-card hand.
2. Rules: Test each rule, in order, for a matching discard. For example,
   "Discard: sum to 15, losing <=1" matches if you can discard two cards that
   sum to 15, without costing you more than 1 point relative to the max value.
   The last rule, "keep the max value," always matches.
3. Ties: In some cases, there may be more than one discard that matches the
   rule. In this case, apply the tiebreakers in order. For example, "Discard
   most disconnected cards" means, among the tied discards, give up the two
   cards furthest apart in rank. After applying all tiebreakers, no ties can
   remain.

### Example
You're the dealer, and are dealt 5 6 7 8 10 K. This is the
decision process:
1. Find your best keep. The top-scoring four cards are 5-6-7-8: a run of four
   (4) plus a fifteen from 7+8 (2) = 6 points. So "max value" = 6, and every
   rule measures its "loss" against that.
2. Walk the (dealer) rules in order. Rule 1 is "discard two cards summing to
   15, losing <=1." Can you? Yes, both 5+10 and 5+K make 15. Either keeps 6-7-8
   plus a ten-card = 5 points, so it costs 1 point off your best keep, which is
   within the rule's loss budget. Rule 1 is matched. (You're deliberately
   giving up a hand point, but you're putting a 5 and a fifteen into your own
   crib, which is worth more than that point on average.)
3. Break the tie. Two discards qualify (5-10 and 5-K). Apply the tiebreakers:
   "keep the most points" — both lose 1, still tied. "Most
   disconnected" — 5 and K are further apart than 5 and 10, so you discard 5-K.

## Pegging
```
RULE

Play a card that scores the most points (15, 31, pair, run).

TIEBREAKERS

  Leading (count is 0)

  1. Not a 5
  2. From a pair
  3. Leave the count under 5
  4. A ten-card
  5. Highest rank

  Following (count > 0)

  1. Leave the count under 5
  2. Don't leave the count at 5/10/21
  3. Don't make a pair
  4. From a pair
  5. Highest rank
```
### Steps
1. Rule: Among the cards you can legally play (count stays <= 31), find the
   ones that score the most points (15/31/pair/run). If nothing scores, that's
   all your legal cards.
2. Ties: Apply the tiebreakers for your situation in order: at each line keep
   only the cards that fit it, or skip the line if none fit. The final
   tiebreaker (play highest rank) always settles it.

### Example
You're leading and holding `5-8-8-K`:
1. Rule 1: You're leading, so all plays score equally (0) -> `{5, 8, 8, K}`.
2. Tiebreaker 1, "not a 5": you have non-5s, so drop the 5 -> `{8, 8, K}`.
3. Tiebreaker 2, "from a pair": the 8s are a pair, so keep them and drop the K
   -> `{8, 8}`. Only one rank is left, so you lead an 8.

## Python implementation

This repo contains an implementation of the strategy in python. Usage:

```python
from memcrib.discard import discard
from memcrib.pegging import play

# discard takes your 6-card hand and whether you're the dealer
keep, toss = discard(["5H", "5S", "4D", "6C", "JH", "KS"], is_dealer=True)

# play takes your remaining hand, the pile, and the running count.
# it returns the card to play, or None when you can't play without passing 31
card = play(hand=["2", "8", "8", "K"], pile=[], count=0) 
```

## Reference engine

Ideally, memcrib could be trained and evaluated against a strong commercial
engine, such as Cribbage Pro or HALSCRIB, but public APIs are not exposed.
Instead, an effort was made to build the strongest possible reference engine.
See [here](doc/ref.md) for more information.

## Learning memcrib

The repo also includes an [interactive tool](doc/coach.md) for learning memcrib.


