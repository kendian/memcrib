"""Produce the reference-engine table in doc/ref.md: the current memcrib sheet
vs three opponents in Richard Moulton's Cribbage framework --
  1. plain Myrmidon,
  2. exact-Schell discard + Myrmidon's (heuristic) pegging,
  3. exact-Schell discard + memcrib's Bayesian rollout pegging (--ns is its
     per-decision budget; >= 1820 is fully exact).

Every statistic comes from one set of full games to 121. Deal j of game g is
drawn from random.Random(f(seed, g, j)) -- a function of nothing else -- so
every row deals identical card sequences no matter what any engine does with
the global rng, and any single deal can be reconstructed on demand. Each
deal's pegging/show components are recorded as the games run: the per-hand
columns and the per-game margin reconcile exactly. Deals truncated by the end
of a game (in pegging or in the pone-first show count) are ordinary deals and
included.

Moulton's framework is GPL and is not bundled here -- point this script at a
local clone: https://github.com/richard-moulton/Cribbage

usage:
  python scripts/compare_ref.py PATH_TO_MOULTON_REPO \
      [--games 10000] [--ns 16] [--myrmidon-sims 30] [--seed 20260701] [--only-ref]
"""

import argparse
import random
import sys
import warnings


def build(repo):
    """import Moulton's framework from `repo` and return the pieces we need."""
    sys.path.insert(0, repo)
    warnings.filterwarnings("ignore")
    from Arena import Arena
    from Cribbage import Cribbage
    from Myrmidon import Myrmidon
    from Player import Player

    from memcrib.cards import RANKS
    from memcrib.discard import discard as mem_discard
    from memcrib.pegging import play as mem_play
    from memcrib.ref import schell
    from memcrib.ref.bayesian import BayesianPegger

    suit = {1: "S", 2: "H", 3: "D", 4: "C"}

    def cstr(c):
        return RANKS[c.rank.value - 1] + suit[c.suit.value]

    def crank(c):
        return RANKS[c.rank.value - 1]

    def _throw(player, is_dealer, toss):
        crib = []
        for cs in toss:
            for i, c in enumerate(player.hand):
                if cstr(c) == cs:
                    crib.append(player.hand.pop(i))
                    break
        player.createPlayHand()
        return crib

    class MemcribEngine(Player):
        """the memcrib sheet as a Moulton Player."""

        def __init__(self, number, verbose=False):
            super().__init__(number)
            self.name = "memcrib"

        def throwCribCards(self, numCards, gameState):
            is_dealer = gameState["dealer"] == (self.number - 1)
            _, toss = mem_discard([cstr(c) for c in self.hand], is_dealer)
            return _throw(self, is_dealer, toss)

        def playCard(self, gameState):
            count = gameState["count"]
            pile = [crank(c) for c in gameState["inplay"]]
            choice = mem_play([crank(c) for c in self.playhand], pile, count)
            if choice is None:
                return None
            for i, c in enumerate(self.playhand):
                if crank(c) == choice and count + c.value() <= 31:
                    return self.playhand.pop(i)
            return None

        def explainThrow(self):
            pass

        def explainPlay(self):
            pass

        def learnFromHandScores(self, scores, gameState):
            pass

        def learnFromPegging(self, gameState):
            pass

    class SchellMyrmidon(Myrmidon):
        """exact-Schell discard, Myrmidon's own heuristic pegging."""

        def throwCribCards(self, numCards, gameState):
            is_dealer = gameState["dealer"] == (self.number - 1)
            _, toss = schell.discard([cstr(c) for c in self.hand], is_dealer)
            crib = _throw(self, is_dealer, toss)
            self.cribThrow = crib
            return crib

    class SchellBayes(Player):
        """exact-Schell discard + the memcrib reference pegger. n_samples is
        the per-decision budget: >= 1820 never samples (fully exact)."""

        def __init__(self, number, n_samples=16, verbose=False):
            super().__init__(number)
            self.name = "SchellBayes"
            self.bp = BayesianPegger(n_samples=n_samples, rng=random.Random(1))
            self._dealt6 = []

        def throwCribCards(self, numCards, gameState):
            self._dealt6 = list(self.hand)
            is_dealer = gameState["dealer"] == (self.number - 1)
            _, toss = schell.discard([cstr(c) for c in self.hand], is_dealer)
            return _throw(self, is_dealer, toss)

        def playCard(self, gameState):
            count = gameState["count"]
            legal = [c for c in self.playhand if count + c.value() <= 31]
            if not legal:
                return None
            mine = [crank(c) for c in self.playhand]
            pile = [crank(c) for c in gameState["inplay"]]
            opp_left = gameState["numCards"][1 - (self.number - 1)]
            seen = {cstr(c) for c in self._dealt6}
            st = gameState["starter"]
            if st and not isinstance(st, list):
                seen.add(cstr(st))
            for c in gameState["playorder"]:
                seen.add(cstr(c))
            choice = self.bp.peg(mine, pile, count, [s[0] for s in seen], opp_left)
            for i, c in enumerate(self.playhand):
                if crank(c) == choice and count + c.value() <= 31:
                    return self.playhand.pop(i)
            return None

        def explainThrow(self):
            pass

        def explainPlay(self):
            pass

        def learnFromHandScores(self, scores, gameState):
            pass

        def learnFromPegging(self, gameState):
            pass

    class FixedCribbage(Cribbage):
        """restore Moulton's commented-out hand+crib show (his own scoreHands),
        with two additions:

        1. deal-level seeding: the deck arrangement for deal j of game g comes
           from random.Random(f(seed, g, j)) -- a function of (seed, game,
           deal) alone -- and the starter is the next card of that
           arrangement. every row of a table therefore deals identical card
           sequences, unconditionally: no engine can desync the cards by
           consuming the global rng (Myrmidon's MCEV discard does). call
           ``set_deal_series(seed, g)`` before each game.
        2. per-deal component recording into ``deal_log``: (peg0, peg1, show0,
           show1), where show includes his heels and the crib. pure
           observation of pips deltas, so per-hand and per-game statistics
           come from the same games and reconcile exactly.
        """

        deal_log = None

        def set_deal_series(self, seed, g):
            # j < 1009 (a game is dozens of deals at most) keeps keys unique
            self._deal_key = seed * 100_000_019 + g * 1_009
            self._deal_j = 0

        def deal(self):
            # arrange the fresh deck (rebuilt by resetGame/restoreDeck) from
            # the per-deal rng, then let Moulton's deal() run with its own
            # shuffle neutralized so the arrangement survives
            rng = random.Random(self._deal_key + self._deal_j)
            self._deal_j += 1
            rng.shuffle(self.deck.cards)
            self.deck.shuffle = lambda: None
            super().deal()

        def cut(self, card=None):
            # the starter is part of the same arrangement: the next card
            super().cut(self.deck.cards.pop())

        def playHand(self):
            pl = self.players
            start = [p.pips for p in pl]
            self.deal()
            self.createCrib()
            self.cut()  # his heels land here
            after_cut = [p.pips for p in pl]
            self.play()
            after_play = [p.pips for p in pl]
            self.scoreHands()
            after_show = [p.pips for p in pl]
            if self.deal_log is not None:
                self.deal_log.append(
                    (
                        after_play[0] - after_cut[0],
                        after_play[1] - after_cut[1],
                        (after_cut[0] - start[0]) + (after_show[0] - after_play[0]),
                        (after_cut[1] - start[1]) + (after_show[1] - after_play[1]),
                    )
                )
            self.restoreDeck()
            for player in pl:
                player.reset(self.gameState())

    return {
        "Arena": Arena,
        "MemcribEngine": MemcribEngine,
        "SchellMyrmidon": SchellMyrmidon,
        "SchellBayes": SchellBayes,
        "Myrmidon": Myrmidon,
        "FixedCribbage": FixedCribbage,
    }


def _ci(arr):
    import numpy as np

    return 1.96 * np.std(arr) / (len(arr) ** 0.5)


def run_row(env, opp_factory, n_games, seed):
    """Play ``n_games`` full games and compute the per-hand AND per-game
    statistics from those same games. Deal j of game g is a function of
    (seed, g, j) alone, so every row deals identical card sequences and
    differs only through play; the global rng is reseeded per game purely for
    engine stochasticity (e.g. Myrmidon's sampling), keeping rows exactly
    reproducible. All margins are memcrib - opp; deals truncated by the end
    of the game are ordinary deals and are included. Returns a dict of
    (value, 95% ci) pairs plus deals/game."""
    import numpy as np

    players = [env["MemcribEngine"](1), opp_factory()]
    game = env["FixedCribbage"](players, verboseFlag=False)
    deal_log = []
    game.deal_log = deal_log
    margins = []
    wins = 0
    for g in range(n_games):
        random.seed(seed + g)  # engine stochasticity only, not the deals
        game.set_deal_series(seed, g)
        game.resetGame()
        game.dealer = g % 2
        d = game.playGame()
        wins += d > 0
        margins.append(d)

    peg = [a - b for a, b, _, _ in deal_log]
    show = [c - d for _, _, c, d in deal_log]
    total = [p + s for p, s in zip(peg, show)]
    # the per-deal components must aggregate exactly to the game margins
    assert sum(total) == sum(margins), "deal components disagree with game margins"

    p = wins / n_games
    return {
        "discard": (float(np.mean(show)), _ci(show)),
        "pegging": (float(np.mean(peg)), _ci(peg)),
        "total": (float(np.mean(total)), _ci(total)),
        "game": (sum(margins) / n_games, _ci(margins)),
        "win": (100.0 * p, 196.0 * (p * (1 - p) / n_games) ** 0.5),
        "deals_per_game": len(deal_log) / n_games,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo", help="path to a local clone of Moulton's Cribbage repo")
    p.add_argument("--games", type=int, default=10000)
    p.add_argument(
        "--ns",
        type=int,
        default=16,
        help="reference pegging budget/decision (>= 1820 is fully exact)",
    )
    p.add_argument("--myrmidon-sims", type=int, default=30)
    p.add_argument("--seed", type=int, default=20260701)
    p.add_argument(
        "--only-ref",
        action="store_true",
        help="run only the Schell+Bayesian reference opponent (skip baselines)",
    )
    a = p.parse_args()

    env = build(a.repo)
    sims, ns = a.myrmidon_sims, a.ns
    opponents = [
        ("Myrmidon", lambda: env["Myrmidon"](2, sims, False)),
        ("Schell + Myrmidon-peg", lambda: env["SchellMyrmidon"](2, sims, False)),
        (f"Schell + Bayesian (ns={ns})", lambda: env["SchellBayes"](2, ns)),
    ]
    if a.only_ref:
        opponents = opponents[-1:]

    rows = []
    for label, opp in opponents:
        print(f"[{label}] {a.games} games ...", flush=True)
        rows.append((label, run_row(env, opp, a.games, a.seed)))

    def cell(t):
        return f"{t[0]:+.2f} ±{t[1]:.2f}"

    print(
        "\n| Opponent | Discard/hand | Pegging/hand | Total/hand | Total/game | Win % |"
    )
    print("|---|---|---|---|---|---|")
    for label, r in rows:
        win, wci = r["win"]
        print(
            f"| {label} | {cell(r['discard'])} | {cell(r['pegging'])} | "
            f"{cell(r['total'])} | {cell(r['game'])} | {win:.1f} ±{wci:.1f}% |"
        )
    print(f"\n(deals/game: {rows[0][1]['deals_per_game']:.2f})")


if __name__ == "__main__":
    main()
