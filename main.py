from datetime import datetime, time
from dotenv import load_dotenv

from bot.config import load_config
from bot.odds_provider import TheOddsApi
from bot.engine import build_picks_from_events, build_parlays
from bot.correct_score import best_scoreline
from bot.publisher import send_telegram

def in_active_window(cfg) -> bool:
    start = cfg["time"]["active_window"]["start"]
    end = cfg["time"]["active_window"]["end"]
    hs, ms = map(int, start.split(":"))
    he, me = map(int, end.split(":"))
    now = datetime.now().time()
    return time(hs, ms) <= now <= time(he, me)

def main():
    load_dotenv()
    cfg = load_config("config.yml")

# if not in_active_window(cfg):
#     return

    api = TheOddsApi(
        regions=cfg["odds_provider"]["regions"],
        odds_format=cfg["odds_provider"]["odds_format"]
    )

    sports = api.list_sports()
    sport_keys = [s["key"] for s in sports if s.get("active")]

    picks_all = []
    cs_all = []

    for sport_key in sport_keys:
        try:
            events = api.fetch_odds_for_sport(sport_key)
            picks = build_picks_from_events(cfg, sport_key, events)
            picks_all.extend(picks)

            # Correct score solo para deportes de soccer (heurística por key)
            if cfg["soccer_correct_score"]["enabled"] and "soccer" in sport_key:
                for evnt in events[:3]:  # limite para no gastar API a lo loco
                    home = evnt.get("home_team")
                    away = evnt.get("away_team")
                    if home and away:
                        cs_all.extend(best_scoreline(cfg, home, away))

        except Exception:
            continue

        if len(picks_all) >= int(cfg["filters"]["max_picks_per_day"]):
            break

    picks_all = picks_all[: int(cfg["filters"]["max_picks_per_day"])]
    parlays = build_parlays(cfg, picks_all)

    send_telegram(picks_all, parlays, cs_all[:3])

if __name__ == "__main__":
    main()