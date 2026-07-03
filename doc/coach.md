# Learning memcrib with the coach

`memcrib-coach` is an interactive drill for learning the memcrib sheet by
doing. It fires random discard and pegging prompts, grades each answer against
memcrib, and shows the exact chain of reasoning: which rule fired and which
tiebreaker decided.

```
memcrib-coach
```

It runs until you quit (type `q` at any prompt, or Ctrl-D).

## Options

| Flag | Values | Applies to | Meaning |
|---|---|---|---|
| `--drill` | `discard` / `peg` / `both` | — | which decisions to drill (default `both`) |
| `--role` | `dealer` / `pone` / `both` | discard | which crib role to drill (default `both`) |
| `--position` | `lead` / `follow` / `both` | pegging | lead vs follow (default `both`) |
| `--seed` | integer | — | fix the deal sequence for a repeatable session |

For example:
```
memcrib-coach --drill discard --role pone      # only pone (opponent's-crib) discards
memcrib-coach --drill peg --position lead      # only leading pegging play
```

## Discard drills

You're shown a role and a 6-card hand, and asked for the two cards to throw.
Type them as e.g. `5s 6d` or `5s-6d` — ranks are case-insensitive and tens can
be `10` or `t`. Press **Enter** to reveal memcrib's answer without guessing.

A correct answer:

```
DISCARD | Dealer   hand: 5S 6D 10C JH QC QS
  Discard two cards: 5s 6d
  CORRECT: memcrib discards 5S-6D
  ┌───────────────────────────────┐
  │ Discard: Dealer (max value 9) │
  │                               │
  │ Rules                         │
  │ ✗ Sum to 15, losing <= 1      │
  │ ✗ Any pair, losing <= 1       │
  │ ✗ Sum to 5, losing <= 1       │
  │ ✗ Adjacent (gap 1), losing 0  │
  │ ✗ Gap of 2, losing 0          │
  │ ✓ Contains a 5, losing <= 2   │
  │                               │
  │ Tiebreakers                   │
  │ None                          │
  └───────────────────────────────┘
```

A wrong answer (say you throw the queens instead) prints the same box, headed
`INCORRECT: memcrib discards 5S-6D` — so you see both what you missed and the
rule you should have applied.

Reading the box:

- **`Discard: Dealer (max value 9)`** — the role, and the score of the best
  4-card keep. Every rule's "losing ≤ N" is measured against that max value.
- **Rules** — the rule list for the role, tested top-down. `✗` = didn't fire,
  `✓` = the rule memcrib applied. Here `Contains a 5, losing <= 2` fired:
  memcrib throws the 5 (with the 6) into its own crib, accepting a small
  hand-point loss because a 5 in your crib is worth it.
- **Tiebreakers** — when the firing rule matches more than one discard, the
  shared tiebreakers pick one (`✓` = the preference that decided it). `None`
  means the rule matched a single discard, so no tiebreak was needed.

Suits don't matter: if two discards are equivalent (e.g. the *other* of two
queens), either is graded correct.

## Pegging drills

You're shown your position (lead or follow), the pile, the running count, and
your remaining cards, and asked for one card. Type a rank (`7`, or `10`/`t` for
a ten). Press **Enter** to reveal.

```
PEG | follow   pile: 6   count: 6   your cards: 9 10
  Play a card:
  memcrib plays 9
  ┌──────────────────────────────────────┐
  │ Pegging: Follow                      │
  │                                      │
  │ Rules                                │
  │ ✓ Play for the most immediate points │
  │                                      │
  │ Tiebreakers                          │
  │ None                                 │
  └──────────────────────────────────────┘
```

The box mirrors the discard one: a single always-on rule (play for the most
immediate points), then the **lead** or **follow** tiebreakers. When several
cards tie for the most points, the tiebreakers show `✓`/`✗` for each preference
until one card is left; `None` means the points rule alone settled it (here, the
9 makes fifteen).

## Tips for learning

- **Isolate one list at a time.** `--role dealer`, `--role pone`,
  `--position lead`, `--position follow` each drill a single sheet, which is the
  fastest way to commit one to memory.
- **Reveal, don't guess, when you're new.** Pressing Enter shows memcrib's play
  and the full reasoning — read the chain until the rule order feels automatic.
- **Read the box even when you're right.** The `✓` rule and tiebreaker are the
  memcrib sheet in action; that chain is what you're internalizing.
- **`--seed N`** replays the same sequence, useful for revisiting the same
  decisions.

For the rules and tiebreakers themselves, see the [README](../README.md).
