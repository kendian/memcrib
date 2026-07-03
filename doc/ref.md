# Reference engine

Memcrib was trained and evaluated against the strongest possible reference
engine that could be found or built. (Note that commercial engines, such
as Cribbage Pro or HALSCRIB, do not provide public APIs.)

### Myrmidon

The only publicly available cribbage AI benchmark is Richard Moulton's 
reinforcement learning framework (https://github.com/richard-moulton/Cribbage).
Myrmidon is the strongest agent in that framework.

Based on 10,000 games to 121 (seeded, alternating seats) against the Myrmidon
agent, memcrib wins 69.6% of the time.
| Opponent | Discard/hand | Pegging/hand | Total/hand | Total/game | Win % |
|---|---|---|---|---|---|
| Myrmidon | +1.19 ±0.05 | +0.05 ±0.02 | +1.24 ±0.06 | +11.43 ±0.45 | 69.6 ±0.9% |

[**Methodology:** All tables in this document use the same protocol: 10,000 games per
row, played from identical dealt cards (rows differ only through play), with ±
values giving 95% confidence intervals. The per-hand columns average over all
\~89,000 deals as they occur in the games, including deals cut short by the end
of a game. Therefore, Total/hand × deals/game (~8.9) reconciles exactly with
Total/game. Game-ending effects also mean per-hand components can vary slightly
between rows that share a policy.]

Memcrib gains +1.24 pts on average per deal, and +11.43 pt per game. However,
memcrib's advantage over Myrmidon is due almost entirely to Myrmidon's weak
discard model. Memcrib gains +1.19/hand during discards, but only +0.05 during
pegging play.

Myrmidon uses a Monte-Carlo expected-value (MCEV) heuristic. For every way to
keep 4 cards, it draws `numSims` random starter cards and averages the
resulting hand score, giving a sampled estimate of each keep's cut-averaged
value. It then adds a crib adjustment: for your own crib it discounts cards
that would also score in the crib (you can afford to throw them) and gives a
small bonus for throwing a 5; for the opponent's crib it does the opposite
(penalize throwing cards that would help them). It throws the two lowest-valued
cards. So the "intelligence" is sampling over the unknown cut, and `numSims` is
its strength knob. But the crib estimate is the weak link. It scores just your own
2 thrown cards + a random starter, ignoring the opponent's 2 crib cards and the
real 4-card crib.

## Schell tables

The optimal cribbage discard for all 18,395 distinct 6-card hands (suits
ignored) is known. The expected value of a given 4-card hand can be calculated
exactly by averaging over all 46 possible cut cards. The expected value of the
crib, either your own or your opponent's, is tabulated in Michael Schell's
discard tables (http://www.cribbageforum.com/SchellDiscard.htm), derived from
tables compiled by Hessel, Rasmussen and Bowman. This is the method used by
Anthony Myers in the reference book "Cribbage Discards" (2020). One caveat:
this targets average expected points from the hand and crib only. It doesn't
account for pegging, or for the score situation (playing defensively when
you're ahead, etc.). It's a discard-EV benchmark, not a complete game strategy.

Replacing the Myrmidon discard strategy with the full Schell tables changes
the outcome considerably.
| Opponent | Discard/hand | Pegging/hand | Total/hand | Total/game | Win % |
|---|---|---|---|---|---|
| Myrmidon | +1.19 ±0.05 | +0.05 ±0.02 | +1.24 ±0.06 | +11.43 ±0.45 | 69.6 ±0.9% |
| Schell + Myrmidon-peg | −0.14 ±0.05 | +0.10 ±0.02 | −0.04 ±0.06 | −0.33 ±0.45 | 49.2 ±1.0% |

The discard strategy swap moves memcrib from 69.6% → 49.2% win rate.
Memcrib's memorable discard costs ~0.14/hand vs exact Schell, but
its pegging gains ~0.10/hand over Myrmidon's play. The two nearly cancel to
-0.04/hand.

Somewhat counter-intuitively, memcrib's pegging advantage increased from +0.05
-> +0.10 when swapping the Schell tables, which is outside the 95% confidence
intervals. The pegging logic is identical in both runs; only the discard
changed. Memcrib's discards are also unchanged, so the shift has to come from
which four cards Schell+Myrmidon brings to the play phase. Schell discards
purely for the show and ignores pegging entirely, and it does so exactly. So
although it systematically keeps the most show-optimal hands, these are
sometimes pegging-awkward.

## Bayesian pegging

Myrmidon pegging uses a greedy one-ply heuristic. For each legal card it scores
10 × immediate peg points + rank, then adjusts: penalize plays that leave the
count at a trap (5/10/21, which a ten-card punishes) and favor leaving the
count under 5. It plays the highest-scoring card. So, take the points now,
avoid gift counts, and otherwise lean high. There is no lookahead, and no 
notion of what the opponent holds.

It is possible to do even better using a Bayesian pegger that uses a Monte-Carlo 
rollout with opponent sampling. For each legal card it draws N plausible 
opponent hands (consistent with the cards it's seen), plays the rest of the 
round out for each, and averages the net pegging (my future points − opponent's 
future points). If N exceeds the number of possible legal opponent hands at
any stage, it simply enumerates all possible hands exactly. It plays the 
card with the best expected net. It's a search over the remaining sequence, 
weighted by uncertainty about the opponent.

That difference — static evaluation vs. probabilistic/exact search — buys three
things: 

- It values the whole sequence, not just this card. Pegging points are mostly
positional: the last-card point, forcing a go, holding a card to pair or
complete a run later, and denying the opponent a response. A rollout sees all of
that because it plays to the end; Myrmidon only sees the immediate score, so it
can't knowingly pass up 0 points now to set up 3 later, or grab the last card.
- Its risk assessment is context-aware, not blanket. Myrmidon's "avoid 5/10/21"
is a fixed rule; it dodges those counts whether or not the opponent can
actually punish them. The Bayesian only fears a trap count to the extent that
its sampled opponents actually hold the card to exploit it. If the ten-cards
are mostly accounted for, it'll happily leave the count at 10; Myrmidon won't.
- It resolves the greed-vs-safety tradeoff by actual expected value. Myrmidon 
hard-codes the tradeoff (points weighted 10×, two static nudges). The Bayesian 
computes it: "taking this pair for 2 exposes a pair-royal — do the sampled 
opponents pair back often enough that declining is worth more?" 

Swapping out the Myrmidon pegger with a Bayesian pegger leads to a modest
additional gain:
| Opponent | Discard/hand | Pegging/hand | Total/hand | Total/game | Win % |
|---|---|---|---|---|---|
| Myrmidon | +1.19 ±0.05 | +0.05 ±0.02 | +1.24 ±0.06 | +11.43 ±0.45 | 69.6 ±0.9% |
| Schell + Myrmidon-peg | −0.14 ±0.05 | +0.10 ±0.02 | −0.04 ±0.06 | −0.33 ±0.45 | 49.2 ±1.0% |
| Schell + Bayesian (ns=16) | −0.16 ±0.05 | −0.15 ±0.02 | −0.31 ±0.06 | −2.73 ±0.46 | 45.2 ±1.0% |

The main difference in the two Schell rows is pegging: +0.10 → −0.15. 
That 0.25/hand swing is entirely the opponent's pegging strength (Myrmidon's 
greedy heuristic vs. the bayesian rollout). Memcrib's pegging sits squarely 
between the two. It beats Myrmidon's greedy play (+0.10) but loses to the 
16-sample bayesian rollout (−0.15). So memcrib's memorable pegging strategy 
is better than a one-ply heuristic and worse than a rollout search.

**Based on this result, Schell + Bayesian was selected as the reference engine
for memcrib training and evaluation.**

Finally, note that a Bayesian pegger also has its own strength knob: `ns` is a
per-decision budget on the number of opponent holdings evaluated. Whenever the
possible holdings fit within the budget they are all enumerated exactly (the
possibilities collapse as the opponent plays, so late decisions are exact even
at small budgets); only above it does the pegger sample. `ns=16` keeps run
times short (~5 min over 10k games) at a modest cost in strength. At
`ns=1820`, the number of distinct 4-card holdings, no decision ever samples,
giving the full enumerative rollout, exact and deterministic.

| Opponent | Discard/hand | Pegging/hand | Total/hand | Total/game | Win % |
|---|---|---|---|---|---|
| Myrmidon | +1.19 ±0.05 | +0.05 ±0.02 | +1.24 ±0.06 | +11.43 ±0.45 | 69.6 ±0.9% |
| Schell + Myrmidon-peg | −0.14 ±0.05 | +0.10 ±0.02 | −0.04 ±0.06 | −0.33 ±0.45 | 49.2 ±1.0% |
| Schell + Bayesian (ns=16) | −0.16 ±0.05 | −0.15 ±0.02 | −0.31 ±0.06 | −2.73 ±0.46 | 45.2 ±1.0% |
| Schell + Bayesian (ns=32) | −0.16 ±0.05 | −0.21 ±0.02 | −0.37 ±0.06 | −3.29 ±0.45 | 44.2 ±1.0% |
| Schell + Bayesian (ns=64) | −0.17 ±0.05 | −0.25 ±0.02 | −0.42 ±0.06 | −3.69 ±0.45 | 43.3 ±1.0% |
| Schell + Bayesian (ns=128) | −0.18 ±0.05 | −0.27 ±0.02 | −0.45 ±0.06 | −3.98 ±0.45 | 43.0 ±1.0% |
| Schell + Bayesian (ns=256) | −0.18 ±0.05 | −0.29 ±0.02 | −0.47 ±0.06 | −4.15 ±0.45 | 42.6 ±1.0% |
| Schell + Bayesian (ns=512) | −0.18 ±0.05 | −0.30 ±0.02 | −0.47 ±0.06 | −4.15 ±0.45 | 42.6 ±1.0% |
| Schell + Bayesian (exact) | −0.18 ±0.05 | −0.29 ±0.02 | −0.47 ±0.06 | −4.15 ±0.45 | 42.6 ±1.0% |

The ladder converges by ns≈256. At the final exact reference, memcrib gives up
4.15 ±0.45 points per game and wins 42.6 ±1.0% of its games.

## Distance from true optimal

The exact reference is the limit of its own design, not of cribbage. Three
known gaps remain between it and true optimal play:

- The Schell discard optimizes hand and crib show value only. A discard
  strategy that also weighed the pegging value of the kept cards would change
  the preferred discard on a meaningful fraction of hands.
- The pegger averages over opponent holdings weighted only by card
  availability, and finishes each rollout with a fixed heuristic policy for
  both players. Optimal play would model the opponent: holdings skewed by
  their discard strategy, and information revealed (and concealed) by every
  card they play.
- The engine is score-blind: its inputs are the hand, pile, count, and seen
  cards; the running game score is not among them. It maximizes expected
  point margin, while the real objective is winning the game. Near 121 the
  two diverge (playing on versus playing off, positional endgame play), and
  none of that is modeled.

So "exact" means the exact expectation under this engine's model of the game,
not solved cribbage. A stronger reference would need pegging-aware discards,
an opponent model, and win-probability play. Memcrib's regret against such an
engine would be somewhat larger than the 4.15/game measured here.

## Python

Both halves of the reference engine are in this repo: the exact-Schell
discarder (`memcrib.ref.schell`) and the Bayesian rollout pegger
(`memcrib.ref.bayesian`). Together they form the Schell + Bayesian reference.

```python
from memcrib.ref import schell
from memcrib.ref.bayesian import BayesianPegger

# Schell discarder -- the exact-EV throw (46-cut hand EV + Schell crib tables).
# takes a 6-card hand and whether you're the dealer; returns (keep, toss)
keep, toss = schell.discard(["5H", "5S", "4D", "6C", "JH", "KS"], is_dealer=True)
# -> (['5H', '5S', '4D', '6C'], ['JH', 'KS'])

# Bayesian pegger -- rollout play. `n_samples` (ns) is a per-decision budget:
# holdings are enumerated exactly whenever they fit within it, sampled above
# it. more -> stronger, slower; n_samples=1820 never samples (the exact,
# deterministic reference)
pegger = BayesianPegger(n_samples=16)

# peg(mine, pile, count, seen, opp_left) -> the rank to play, or None on a
# forced "go". everything is rank-only (e.g. "5", "T"):
#   mine     : your remaining hand
#   pile     : ranks played since the last count reset
#   count    : the running count
#   seen     : every card you can rule out of the opponent's hand -- your
#              original six + the cut + all cards played so far
#   opp_left : how many cards the opponent still holds
card = pegger.peg(
    mine=["6", "8", "8", "K"],
    pile=["5"],
    count=5,
    seen=["5", "5", "4", "6", "J", "K", "9"],
    opp_left=3,
)
# -> "K"
```


