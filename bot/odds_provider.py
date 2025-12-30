import os
import requests
from typing import Any, Dict, List

class TheOddsApi:
    BASE = "https://api.the-odds-api.com/v4"

    def __init__(self, regions: str = "us", odds_format: str = "decimal"):
        self.api_key = os.getenv("ODDS_API_KEY")
        if not self.api_key:
            raise RuntimeError("Falta ODDS_API_KEY en .env")
        self.regions = regions
        self.odds_format = odds_format

    def list_sports(self) -> List[Dict[str, Any]]:
        url = f"{self.BASE}/sports"
        r = requests.get(url, params={"apiKey": self.api_key}, timeout=30)
        r.raise_for_status()
        return r.json()

    def fetch_odds_for_sport(self, sport_key: str) -> List[Dict[str, Any]]:
        url = f"{self.BASE}/sports/{sport_key}/odds"
        params = {
            "apiKey": self.api_key,
            "regions": self.regions,
            "oddsFormat": self.odds_format,
            "markets": "h2h,spreads,totals",
        }
        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        return r.json()