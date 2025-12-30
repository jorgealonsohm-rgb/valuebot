from dataclasses import dataclass
from math import exp, factorial
from typing import List, Tuple, Dict, Any

from .soccer_stats import FootballData, avg_goals_from_matches

@dataclass
class CorrectScorePick:
    event: str
    scoreline: str
    prob: float
    min_acceptable_odds: float
    stake_mxn: int
    note: str

def poisson_pmf(k: int, lam: float) -> float:
    return (exp(-lam) * (lam ** k)) / factorial(k)

def estimate_lambdas(home_scored: float, home_conceded: float,
                     away_scored: float, away_conceded: float) -> Tuple[float, float]:
    lam_home = 0.5 * home_scored + 0.5 * away_conceded
    lam_away = 0.5 * away_scored + 0.5 * home_conceded
    lam_home = max(0.2, min(3.5, lam_home))
    lam_away = max(0.2, min(3.5, lam_away))
    return lam_home, lam_away

def best_scoreline(cfg: Dict[str, Any], home: str, away: str) -> List[CorrectScorePick]:
    c = cfg["soccer_correct_score"]
    if not c.get("enabled", False):
        return []

    fd = FootballData()
    home_id = fd.search_team_id(home)
    away_id = fd.search_team_id(away)
    if not home_id or not away_id:
        return []

    limit = int(c.get("recent_matches", 10))
    hm = fd.team_recent_matches(home_id, limit=limit)
    am = fd.team_recent_matches(away_id, limit=limit)

    home_scored, home_conceded = avg_goals_from_matches(hm, home_id)
    away_scored, away_conceded = avg_goals_from_matches(am, away_id)

    lam_h, lam_a = estimate_lambdas(home_scored, home_conceded, away_scored, away_conceded)

    max_g = int(c.get("max_goals_each_team", 6))
    min_prob = float(c.get("min_prob", 0.06))
    margin = float(c.get("min_value_margin", 0.08))
    stake = int(c.get("stake_mxn", 10))

    best = None
    for h in range(0, max_g + 1):
        for a in range(0, max_g + 1):
            p = poisson_pmf(h, lam_h) * poisson_pmf(a, lam_a)
            if p < min_prob:
                continue
            if best is None or p > best[2]:
                best = (h, a, p)

    if not best:
        return []

    h, a, p = best
    # Cuota mínima aceptable: (1/p) con margen a favor (value)
    min_odds = (1.0 / p) * (1.0 + margin)

    return [CorrectScorePick(
        event=f"{home} vs {away}",
        scoreline=f"{h}-{a}",
        prob=float(p),
        min_acceptable_odds=float(min_odds),
        stake_mxn=stake,
        note="Correct Score (alto riesgo) — usar solo si Playdoit ofrece cuota >= cuota mínima aceptable."
    )]