from dataclasses import dataclass
from math import prod
from typing import Any, Dict, List, Optional

@dataclass
class Pick:
    sport: str
    event: str
    market: str
    selection: str
    odds: float
    p_model: float
    ev: float
    stake_mxn: int
    note: str

@dataclass
class Parlay:
    label: str
    legs: List[Pick]
    total_odds: float
    stake_mxn: int
    note: str

def implied_prob(odds: float) -> float:
    return 1.0 / odds if odds and odds > 1.0 else 0.0

def conservative_prob(p_implied: float) -> float:
    return max(0.0, min(1.0, p_implied - 0.04))

def ev_value(p: float, odds: float) -> float:
    return p * odds - 1.0

def decide_stake(cfg: Dict[str, Any], ev: float) -> int:
    mn = int(cfg["bank"]["min_bet_mxn"])
    mx = int(cfg["bank"]["max_bet_mxn"])
    return mx if ev >= 0.07 else mn

def pick_allowed(cfg: Dict[str, Any], odds: float, p_model: float, ev: float) -> bool:
    f = cfg["filters"]
    return (
        odds >= float(f["min_odds"])
        and p_model >= float(f["min_model_prob"])
        and ev >= float(f["min_edge_ev"])
    )

def build_picks_from_events(cfg: Dict[str, Any], sport_key: str, events: List[Dict[str, Any]]) -> List[Pick]:
    allowed_markets = set(cfg["safe_market_whitelist"]["generic"])
    picks: List[Pick] = []
    seen_events = set()

    for evnt in events:
        home = evnt.get("home_team", "?")
        away = evnt.get("away_team", "?")
        event_name = f"{home} vs {away}"

        if cfg["filters"].get("one_pick_per_event", True) and event_name in seen_events:
            continue

        bookmakers = evnt.get("bookmakers", [])
        if not bookmakers:
            continue

        b = bookmakers[0]
        markets = b.get("markets", [])

        best_candidate: Optional[Pick] = None

        for m in markets:
            market_key = m.get("key")
            if market_key not in allowed_markets:
                continue

            outcomes = m.get("outcomes", [])
            for o in outcomes:
                name = o.get("name", "selection")
                odds = o.get("price")
                if not odds or float(odds) < float(cfg["filters"]["min_odds"]):
                    continue

                p = conservative_prob(implied_prob(float(odds)))
                evv = ev_value(p, float(odds))
                if not pick_allowed(cfg, float(odds), p, evv):
                    continue

                stake = decide_stake(cfg, evv)
                candidate = Pick(
                    sport=sport_key,
                    event=event_name,
                    market=market_key,
                    selection=name,
                    odds=float(odds),
                    p_model=float(p),
                    ev=float(evv),
                    stake_mxn=int(stake),
                    note="Pick principal conservador (solo h2h/spreads/totals)."
                )
                if (best_candidate is None) or (candidate.ev > best_candidate.ev):
                    best_candidate = candidate

        if best_candidate:
            picks.append(best_candidate)
            seen_events.add(event_name)

        if len(picks) >= int(cfg["filters"]["max_picks_per_day"]):
            break

    return picks

def parlay_total_odds(legs: List[Pick]) -> float:
    return float(prod([p.odds for p in legs]))

def build_parlays(cfg: Dict[str, Any], picks: List[Pick]) -> List[Parlay]:
    if not cfg.get("parlays", {}).get("enabled", False):
        return []

    out: List[Parlay] = []
    picks_sorted = sorted(picks, key=lambda p: p.ev, reverse=True)

    def select_legs(max_legs: int, one_leg_per_event: bool, min_leg_odds: float) -> List[Pick]:
        legs = []
        used = set()
        for p in picks_sorted:
            if p.odds < min_leg_odds:
                continue
            if one_leg_per_event and p.event in used:
                continue
            legs.append(p)
            used.add(p.event)
            if len(legs) >= max_legs:
                break
        return legs

    # SAFE parlay
    safe_cfg = cfg["parlays"]["safe"]
    if safe_cfg.get("enabled", True):
        legs_pool = select_legs(
            max_legs=int(safe_cfg["legs_max"]),
            one_leg_per_event=bool(safe_cfg.get("one_leg_per_event", True)),
            min_leg_odds=float(safe_cfg.get("min_leg_odds", 1.5)),
        )
        # intenta con 2 y luego 3
        for k in [2, 3]:
            if len(legs_pool) < k:
                continue
            legs = legs_pool[:k]
            total = parlay_total_odds(legs)
            if total < float(safe_cfg["target_total_odds_min"]):
                continue
            if total > float(safe_cfg["target_total_odds_max"]):
                continue
            out.append(Parlay(
                label="SAFE",
                legs=legs,
                total_odds=total,
                stake_mxn=int(safe_cfg["stake_mxn"]),
                note="Parlay SAFE (2–3 legs). Sigue siendo más riesgoso que simple; stake mínimo."
            ))
            break

    # CRAZY parlay (alto riesgo)
    crazy_cfg = cfg["parlays"]["crazy"]
    if crazy_cfg.get("enabled", True):
        legs_pool = select_legs(
            max_legs=int(crazy_cfg["legs_max"]),
            one_leg_per_event=bool(crazy_cfg.get("one_leg_per_event", True)),
            min_leg_odds=float(crazy_cfg.get("min_leg_odds", 1.5)),
        )
        # arma de 5 a 8 (usa lo máximo posible)
        k = min(len(legs_pool), int(crazy_cfg["legs_max"]))
        if k >= int(crazy_cfg["legs_min"]):
            legs = legs_pool[:k]
            total = parlay_total_odds(legs)
            if total >= float(crazy_cfg["target_total_odds_min"]):
                out.append(Parlay(
                    label="CRAZY",
                    legs=legs,
                    total_odds=total,
                    stake_mxn=int(crazy_cfg["stake_mxn"]),
                    note="Parlay CRAZY (alto riesgo). Solo stake mínimo."
                ))

    return out