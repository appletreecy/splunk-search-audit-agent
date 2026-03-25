import re
from app.models import SavedSearch, Finding


HEAVY_COMMANDS = {
    "join": 10,
    "transaction": 10,
    "map": 10,
    "append": 8,
    "appendcols": 8,
    "mvexpand": 6,
}


def cron_frequency_score(cron: str | None) -> tuple[int, list[str]]:
    if not cron:
        return 0, []

    reasons = []

    if cron.startswith("* "):
        reasons.append("Runs every minute")
        return 30, reasons

    if cron.startswith("*/5 "):
        reasons.append("Runs every 5 minutes")
        return 20, reasons

    if cron.startswith("*/10 "):
        reasons.append("Runs every 10 minutes")
        return 10, reasons

    return 3, ["Scheduled search"]

def time_window_score(earliest: str | None, cron: str | None) -> tuple[int, list[str]]:
    reasons = []
    if not earliest:
        return 10, ["No explicit earliest time"]

    e = earliest.lower()

    if "-24h" in e or "-1d" in e:
        reasons.append(f"Wide lookback window: {earliest}")
        return 20, reasons

    if "-7d" in e:
        reasons.append(f"Very wide lookback window: {earliest}")
        return 25, reasons

    if "-30d" in e:
        reasons.append(f"Extremely wide lookback window: {earliest}")
        return 25, reasons

    return 0, []

def spl_pattern_score(search: str) -> tuple[int, list[str], list[str]]:
    s = search.lower()
    score = 0
    reasons = []
    recs = []

    for cmd, pts in HEAVY_COMMANDS.items():
        if re.search(rf"\|\s*{re.escape(cmd)}\b", s):
            score += pts
            reasons.append(f"Uses heavy command: {cmd}")

        if "index=" not in s:
            score += 8
            reasons.append("Missing explicit index restriction")
            recs.append("Add index= to narrow the search scope")

        if "sourcetype=" not in s and "from datamodel" not in s and "tstats" not in s:
            score += 4
            reasons.append("Missing obvious sourcetype/datamodel narrowing")
            recs.append("Add sourcetype= or use a more selective base search")

        if "| sort 0" in s:
            score += 6
            reasons.append("Uses sort 0")
            recs.append("Avoid full unbounded sort where possible")

        return score, reasons, recs


def score_search(s: SavedSearch) -> Finding:
    score = 0
    reasons = []
    recommendations = []

    if s.disabled:
        return Finding(
            name=s.name,
            owner=s.owner,
            app=s.app,
            risk_score=0,
            risk_level="low",
            reasons=["Disabled search"],
            recommendations=[]
        )

    a, r = cron_frequency_score(s.cron_schedule)
    score += a
    reasons.extend(r)

    b, r = time_window_score(s.earliest_time, s.cron_schedule)
    score += b
    reasons.extend(r)

    c, r, recs = spl_pattern_score(s.search)
    score += c
    reasons.extend(r)
    recommendations.extend(recs)

    if s.actions:
        score += 3
        reasons.append("Has alert action(s) enabled")

    if s.is_scheduled:
        score += 2

    score = min(score, 100)

    if score >= 75:
        level = "critical"
    elif score >= 50:
        level = "high"
    elif score >= 25:
        level = "medium"
    else:
        level = "low"

    if "transaction" in s.search.lower():
        recommendations.append("Replace transaction with stats/eventstats where possible")
    if s.earliest_time and ("-24h" in s.earliest_time.lower() or "-7d" in s.earliest_time.lower()):
        recommendations.append("Reduce lookback window if the use case allows")
    if s.cron_schedule and (s.cron_schedule.startswith("* ") or s.cron_schedule.startswith("*/5 ")):
        recommendations.append("Consider reducing schedule frequency or staggering start times")

    recommendations = list(dict.fromkeys(recommendations))

    return Finding(
        name=s.name,
        owner=s.owner,
        app=s.app,
        risk_score=score,
        risk_level=level,
        reasons=reasons,
        recommendations=recommendations
    )

