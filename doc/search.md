# How memcrib was found

The memcrib strategy was not written down from experience. It is the product
of a computer search, followed by a final round of human curation. The early
stages optimize each phase cheaply against an exact (or near-exact) phase
oracle. The last automated stage re-optimizes everything jointly against the
objective that actually matters, full-game outcomes versus the reference
engine. The final pass trades a measured few hundredths of a point for
memorability.

The search tooling itself is not part of this repo, but the method is described
here in enough detail to judge the result, or to reimplement it. The evaluation
half *is* in this repo. The discard oracle can be regenerated with
`scripts/discard_ev.py`, the sheet's discard regret with
`scripts/compare_schell.py`, and the full-game results with
`scripts/compare_ref.py`.

## A vocabulary of memorable rules

Memorability is enforced structurally. The search can only build sheets out of
pieces a human can recognize at a glance, and only a few of them.

A candidate **discard rule** is a conjunction of up to three parts:

- A **shape**, a predicate on the two discarded ranks. The families searched
  are pair of 5s, any pair, sum to 15, sum to 5, contains a 5, adjacent
  (gap 1), gap of 2, connected (gap 1–2), one or two ten-cards, wide
  (gap ≥ 3), very wide (gap ≥ 4), and every rank-specific pair (10-K, Q-K,
  9-K, ...). The rank-specific pairs make the vocabulary complete, since any
  rank-based policy is reachable with enough rules. The interesting question
  is what a *short* list can do.
- A **loss budget**, written "...losing ≤ N" (N in 0–3) and measured against
  the best 4-card keep, which a player can count at the table. This qualifier
  is the crucial ingredient. Blunt shape rules can't beat "keep the most
  points": discarding 5-5 is usually a blunder, because its value is in your
  hand. But "discard 5-5 *when it's cheap*" is a good rule. The budget is what
  turns a shape into a decision.
- An optional **keep clause**, a condition on the four cards kept ("...and
  keep no ten-card", "...unless it keeps a pair"). Pegging quality lives in
  the keep, not the toss, and the keep clause is the channel through which it
  can enter a rule.

A **sheet** is an ordered list of these rules applied first-match, ending in
the always-true "keep the max value." The second layer is the **tiebreaker**.
When a rule fires, several discards usually satisfy it, and the player still
needs exactly one. A tiebreaker is an ordered list of memorable preferences
(keep the most points, prefer not to discard a 5, give your most disconnected
cards, avoid discarding a pair / a fifteen / adjacent cards / a ten-card, ...)
applied lexicographically. The *order* is itself policy. Ranking "don't
discard a 5" ahead of "keep the most points" means giving up a hand point
rather than handing over a 5.

Pegging uses the same structure with every loss budget at zero. There is one
universal rule (play the most immediate points), and ordered preference lists
(from a pair, not a 5, leave the count under 5, avoid 5/10/21, don't make a
pair, a ten-card, highest rank, ...) break the ties.

## Stage 1: Discard rules against an exact oracle

The discard search has a computable ground truth. For each of the 18,395
distinct 6-card hands (rank multisets, suits ignored), every one of the 15
possible discards has an exact value. That value is the 46-cut average hand
score, plus (dealer) or minus (pone) the expected crib value from Schell's
tables. This is the method that reproduces Myers' *Cribbage Discards* (2020),
and it is the discard half of the [reference engine](ref.md).

A strategy's **regret** on a hand is the optimum's total minus the total of
the discard the strategy picks. Each hand is weighted by how many actual deals
realize it (the product of C(4, count) over its ranks). The weights sum to
C(52,6) = 20,358,520, so the loss function is the *exact* expected points
given up per deal, an enumeration rather than a simulation. A game to 121 runs
~8.83 deals with the deal alternating, so:

> per-game regret ≈ 4.42 × (dealer regret/deal + pone regret/deal)

Discarding skill overall is worth ~33 points per game by this measure (the
regret of discarding at random), which puts the numbers below in scale.

Against this oracle, rule lists and tiebreakers are learned jointly, per role.
The rule list is built greedily by **best insertion**, which tries every
vocabulary rule at every position and keeps the insertion that most reduces
weighted regret. A **polish** pass then retries removals and swaps. With the
rules fixed, the tiebreaker is searched **exhaustively**, over every ordered
subset of the preference vocabulary up to length 3. The two layers alternate
until neither changes.

How many rules to keep is read off the regret-vs-rule-count curve rather than
fixed in advance. The two roles differ sharply. The dealer curve has a knee,
with the first few rules doing most of the work. Pone declines gradually,
because its optima are spread across many specific pairs, each worth a little.

Two audits shaped the sheet more than the vocabulary did:

- **Testing published advice found nothing.** The heuristics of the cribbage
  canon (sum to 11, contains-a-3, and other low-card variants) were added to
  the vocabulary and never selected.
- **Ranking the worst hands found the real leaks.** Sorting hands by weighted
  regret showed the pone sheet systematically giving the opponent a 5 (e.g.
  discarding 5-10 under a plain "contains a ten-card" rule). Constraining the
  relevant families with "but no 5" was the largest single improvement in the
  project. Notably, a blunt "pone never discards a 5" does *worse*, because
  sometimes the 5-discard genuinely is optimal. The search rediscovers the
  oldest pone heuristic in the game, and locates exactly where it's true.

Where the published sheet lands against this stage's oracle (reproduce with
`scripts/compare_schell.py`):

| strategy | dealer/deal | pone/deal | per game |
|---|---:|---:|---:|
| random discard | 3.608 | 3.842 | ~32.9 pts |
| keep-most-points | 0.435 | 0.650 | ~4.8 pts |
| MEMCRIB | 0.107 | 0.138 | ~1.08 pts |
| Schell optimum | 0 | 0 | 0 |

Memcrib picks a non-optimal discard on roughly one hand in five as dealer and
one in four as pone. These are almost all near-misses costing a small fraction
of a point, not blunders.

## Stage 2: Pegging against the rollout reference

Comparing sheet play against the [Bayesian rollout reference](ref.md) showed
that ~97% of the reference's departures are among *equal-scoring* plays,
meaning leads and no-score follows. The other ~3% are genuine point sacrifices
that need lookahead. No memorable rule captures them, so the sheet doesn't
try. This confirms the one-rule-plus-tiebreakers shape, and the search only
has to order the preference lists. A greedy search does so against a frozen,
seeded oracle of rollout values, with the LEAD list ordered on count-0 states
and the FOLLOW list on count>0 states. "From a pair" proved the load-bearing
preference. Leading from a pair (to pair the reply or threaten pair-royal)
accounts for most of the pegging gain over a count-only sheet.

## Stage 3: Joint retrain on full-game outcomes

Phase oracles are proxies. The Schell optimum ignores pegging, and
rollout-value regret is noisy and correlates imperfectly with winning. So the
last automated stage retrains the entire sheet, from scratch, directly on the
true objective, **mean per-game point margin over full games to 121 against
the Schell + Bayesian reference engine**.

The search state is the whole strategy at once: both discard rule lists, both
discard tiebreakers, and four pegging preference lists (lead/follow for each
seat). The moves are single insertions (best-insertion over the full
vocabulary), removals, and adjacent swaps. Because the objective is noisy, the
machinery is built around variance control:

- **Common random numbers.** Every candidate is evaluated on the same fixed
  deal set, with seats alternated, so candidates differ only by their
  decisions and comparisons are paired.
- **Successive halving.** Each round, all candidate moves are first scored
  cheaply (a few hundred games). Only the top survivors are confirmed at full
  budget (thousands of games).
- **Significance-gated acceptance.** A move is accepted only if its CRN-paired
  mean gain exceeds ~1.5 standard errors. The search stops when no move clears
  the bar, rather than chasing noise.
- **Held-out validation.** The final sheet is re-scored on a fresh deal set it
  was never trained on, and that validation margin is the reported number.

This stage settles questions the phase oracles can't, such as whether a
discard rule that costs show points earns them back in the play. It is the
arbiter for every structural choice below.

## Stage 4: curation

The published sheet is **not the verbatim output of any single run**. The
search stages produce sheets that are near-optimal but idiosyncratic, with
per-seat special cases, redundant rules, and awkward shape names. A final
human pass curated and regularized them for *subjective* memorability,
preferring shared structure over per-role exceptions, shorter lists over
marginal rules, and shapes with natural names. Every curated change was
re-measured against the full-game objective, and only changes with a
negligible measured cost were kept.

One example survives in the sheet: pegging uses two position lists (lead and
follow) shared by both seats, rather than the searched per-seat sheets (dealer
and pone). The shared form measured at ~0.03 points/game, was win-rate neutral,
and is much easier to memorize. (A single-list variant was also tested, and
fails.) So the numbers in this repo describe the curated sheet as published,
not a raw search optimum. The sheet is best read as "within measurement noise
of the search output, and chosen for subjective memorability."

## What the compression costs

The stage-1 table above covers the discard phase in isolation. The sheet's
full cost covers discard and pegging together, measured over complete games
against the reference engine and against Myrmidon. That evaluation is the
subject of [doc/ref.md](ref.md).

## Caveats

- Both the training objective and the evaluation use the same reference engine
  (Schell + Bayesian), so the headline numbers are against the opponent the
  sheet was tuned for. The retrain validates on held-out *deals*, which guards
  against overfitting the deal set but not the reference itself. The
  independent check is the Myrmidon result in [ref.md](ref.md).
- The stage-1 oracle enumerates rank multisets, so it is flush-blind. This is
  consistent with memcrib itself, which ignores suits by design, but it means
  suit-aware regret would be slightly higher.
- "Memorable" is a design constraint (small vocabulary, short first-match
  lists, ≤3 tiebreakers) plus, in the last stage, human judgment. The search
  bounds what each memorability concession costs. It does not decide where the
  line sits.
