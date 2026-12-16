"""Online forecasts in home, draw, away order. Each instance covers one league."""

from collections import defaultdict
from dataclasses import dataclass
from math import exp

Odds = tuple[float, float, float]


class Elo:
    def __init__(self, k=20, bonus=60, half_life=None):
        self.k = k
        self.bonus = bonus
        self.half_life = half_life
        self.ratings = {}

    def rating(self, team, day):
        value, last = self.ratings.get(team, (1500, day))
        if self.half_life:
            value = 1500 + (value - 1500) * 2 ** (-(day - last) / self.half_life)
        return value

    def expected(self, home, away, day):
        gap = self.rating(home, day) + self.bonus - self.rating(away, day)
        return 1 / (1 + 10 ** (-gap / 400))

    def predict(self, home, away, day) -> Odds:
        p = self.expected(home, away, day)
        # Heuristic peaks at 26% and preserves P(win) + P(draw)/2.
        draw = 1.04 * p * (1 - p)
        return p - draw / 2, draw, 1 - p - draw / 2

    def update(self, home, away, day, hg, ag):
        actual = 0.5 if hg == ag else float(hg > ag)
        delta = self.k * (actual - self.expected(home, away, day))
        self.ratings[home] = self.rating(home, day) + delta, day
        self.ratings[away] = self.rating(away, day) - delta, day


def mass(rate):
    values = [exp(-rate)]
    for goals in range(1, 31):
        values.append(values[-1] * rate / goals)
    return values


def outcomes(x: float, y: float, rho: float = 0) -> Odds:
    """Independent goals with optional Dixon-Coles low-score adjustment."""
    home, away = mass(x), mass(y)
    draw = win = cumulative = 0.0
    for h, a in zip(home, away):
        win += h * cumulative
        draw += h * a
        cumulative += a
    # Shift mass between 0-0, 1-0, 0-1 and 1-1.
    shift = home[1] * away[1] * rho
    return win + shift, draw - 2 * shift, 1 - win - draw + shift


@dataclass
class Record:
    played: float = 0
    scored: float = 0
    conceded: float = 0
    last: int = 0

    def at(self, day, half_life):
        w = 2 ** (-(day - self.last) / half_life)
        return Record(self.played * w, self.scored * w, self.conceded * w, day)

    def add(self, scored, conceded):
        self.played += 1
        self.scored += scored
        self.conceded += conceded


class Goals:
    """Shrink club averages towards ten matches at the league scoring rate."""

    def __init__(self, half_life=365, rho=0):
        self.half_life = half_life
        self.rho = rho
        self.teams = defaultdict(Record)
        self.league = Record()

    def rates(self, home, away, day):
        league = self.league.at(day, self.half_life)
        h = (league.scored + 30) / (league.played + 20)
        a = (league.conceded + 24) / (league.played + 20)
        avg = (h + a) / 2

        def strength(team):
            r = self.teams[team].at(day, self.half_life)
            scale = (r.played + 10) * avg
            return (r.scored + 10 * avg) / scale, (r.conceded + 10 * avg) / scale

        attack_h, defence_h = strength(home)
        attack_a, defence_a = strength(away)
        return min(6, h * attack_h * defence_a), min(6, a * attack_a * defence_h)

    def predict(self, home, away, day) -> Odds:
        return outcomes(*self.rates(home, away, day), self.rho)

    def update(self, home, away, day, hg, ag):
        self.league = self.league.at(day, self.half_life)
        self.league.add(hg, ag)
        for team, gf, ga in [(home, hg, ag), (away, ag, hg)]:
            self.teams[team] = self.teams[team].at(day, self.half_life)
            self.teams[team].add(gf, ga)
