import os
import requests
from typing import List
from .engine import Pick, Parlay
from .correct_score import CorrectScorePick

def send_telegram(picks: List[Pick], parlays: List[Parlay], cs_picks: List[CorrectScorePick]) -> None:
    token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        raise RuntimeError("Falta TELEGRAM_TOKEN o TELEGRAM_CHAT_ID en .env")

    lines = ["🧠 ValueBot (Playdoit) — cuota≥1.50 | principales seguros\n"]

    if not picks:
        lines.append("✅ No encontré picks que cumplan filtros hoy.")
    else:
        lines.append("📌 PICKS PRINCIPALES:\n")
        for p in picks:
            lines.append(
                f"🏟️ {p.event}\n"
                f"🎯 {p.market} → {p.selection}\n"
                f"📌 Cuota: {p.odds:.2f} | Prob: {p.p_model:.0%} | EV: {p.ev:.1%}\n"
                f"💸 Stake: ${p.stake_mxn} MXN\n"
                f"📝 {p.note}\n"
                "—"
            )

    if parlays:
        lines.append("\n🎰 PARLAYS / COMBINADAS:\n")
        for pr in parlays:
            lines.append(f"🔗 {pr.label} | Cuota total: {pr.total_odds:.2f} | Stake: ${pr.stake_mxn} MXN")
            for i, leg in enumerate(pr.legs, start=1):
                lines.append(f"  {i}) {leg.event} | {leg.market}→{leg.selection} @ {leg.odds:.2f}")
            lines.append(f"📝 {pr.note}\n—")

    if cs_picks:
        lines.append("\n⚽ CORRECT SCORE (ALTO RIESGO):\n")
        for cs in cs_picks:
            lines.append(
                f"🏟️ {cs.event}\n"
                f"🎯 Marcador: {cs.scoreline}\n"
                f"📌 Prob: {cs.prob:.0%} | Cuota mínima aceptable: {cs.min_acceptable_odds:.2f}\n"
                f"💸 Stake: ${cs.stake_mxn} MXN\n"
                f"📝 {cs.note}\n—"
            )

    text = "\n".join(lines)
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    r = requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=30)
    r.raise_for_status()