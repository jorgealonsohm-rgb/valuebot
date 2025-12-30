import os
import requests
from typing import Dict, Any, Tuple, List, Optional

class FootballData:
    BASE = "https://api.football-data.org/v4"

    def __init__(self):
        self.token = os.getenv("FOOTBALL_DATA_TOKEN")
        if not self.token:
            raise RuntimeError("Falta FOOTBALL_DATA_TOKEN en .env")

    def _get(self, path: str, params: Dict[str, Any] | None = None) -> Dict[str, Any]:
        url = f"{self.BASE}{path}"
        headers = {"X-Auth-Token": self.token}
        r = requests.get(url, headers=headers, params=params or {}, timeout=30)
        r.raise_for_status()
        return r.json()

    def search_team_id(self, team_name: str) -> Optional[int]:
        # Nota: según plan, este endpoint puede variar. Si falla, se ajusta a competitions/teams.
        data = self._get("/teams", params={"name": team_name})
        teams = data.get("teams") or []
        if not teams:
            return None
        return int(teams[0]["id"])

    def team_recent_matches(self, team_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        data = self._get(f"/teams/{team_id}/matches", params={"status": "FINISHED", "limit": limit})
        return data.get("matches") or []

def avg_goals_from_matches(matches: List[Dict[str, Any]], team_id: int) -> Tuple[float, float]:
    scored = 0
    conceded = 0
    n = 0

    for m in matches:
        ft = m.get("score", {}).get("fullTime", {})
        home = m.get("homeTeam", {}).get("id")
        away = m.get("awayTeam", {}).get("id")
        hg = ft.get("home")
        ag = ft.get("away")
        if hg is None or ag is None:
            continue

        if home == team_id:
            scored += hg
            conceded += ag
            n += 1
        elif away == team_id:
            scored += ag
            conceded += hg
            n += 1

    if n == 0:
        return (1.2, 1.2)  # fallback
    return (scored / n, conceded / n)