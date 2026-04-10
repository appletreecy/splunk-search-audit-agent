import re
from typing import Any, Dict, Optional


def parse_time_expr_to_minutes(value: Optional[str]) -> Optional[int]:
    """
    Supports common Splunk-style relative time forms like:
    - -15m
    - -24h
    - -7d
    - -1w
    - now

    Returns integer minutes where possible.
    """
    if not value:
        return None

    value = str(value).strip().lower()

    if value == "now":
        return 0

    match = re.fullmatch(r"-([0-9]+)([mhdw])", value)
    if not match:
        return None

    amount = int(match.group(1))
    unit = match.group(2)

    if unit == "m":
        return amount
    if unit == "h":
        return amount * 60
    if unit == "d":
        return amount * 1440
    if unit == "w":
        return amount * 10080

    return None


def cron_interval_minutes(cron_expr: Optional[str]) -> Optional[int]:
    """
    Very simple heuristic for common Splunk cron patterns.
    Focuses on the minute field only, because that is enough
    for the duplicate-overlap risk we want to highlight.

    Examples:
    - */1 * * * *   -> 1
    - */5 * * * *   -> 5
    - 0 * * * *     -> 60
    - */1 2 * * *   -> 1
    - 15 2 * * *    -> 1440
    """
    if not cron_expr:
        return None

    cron_expr = str(cron_expr).strip()
    parts = cron_expr.split()

    if len(parts) != 5:
        return None

    minute, hour, day, month, weekday = parts

    if minute.startswith("*/"):
        try:
            return int(minute[2:])
        except ValueError:
            return None

    if minute == "*":
        return 1

    if re.fullmatch(r"\d+", minute):
        if hour == "*":
            return 60
        return 1440

    return None


def calculate_overlap_signals(old_item: Dict[str, Any], new_item: Dict[str, Any]) -> Dict[str, Any]:
    """
    Derive overlap/duplication signals from the NEW config,
    because the new config is what will drive current/future behavior.
    """
    cron_schedule = new_item.get("cron_schedule")
    earliest_time = new_item.get("earliest_time")
    latest_time = new_item.get("latest_time")

    run_interval_minutes = cron_interval_minutes(cron_schedule)
    earliest_minutes = parse_time_expr_to_minutes(earliest_time)
    latest_minutes = parse_time_expr_to_minutes(latest_time)

    lookback_minutes = None
    if earliest_minutes is not None and latest_minutes is not None:
        # Splunk-style: earliest is usually negative offset, latest often 0 ("now")
        lookback_minutes = abs(earliest_minutes - latest_minutes)

    overlap_ratio = None
    if run_interval_minutes and lookback_minutes is not None and run_interval_minutes > 0:
        overlap_ratio = round(lookback_minutes / run_interval_minutes, 2)

    duplicate_processing_risk = "unknown"
    has_extreme_overlap = False
    heuristic_notes = []

    if lookback_minutes is not None and run_interval_minutes is not None:
        if overlap_ratio is not None:
            if overlap_ratio > 1000:
                duplicate_processing_risk = "high"
                has_extreme_overlap = True
                heuristic_notes.append(
                    "Extreme overlap: each run reprocesses a very large window compared with the schedule interval."
                )
            elif overlap_ratio > 20:
                duplicate_processing_risk = "high"
                heuristic_notes.append(
                    "High overlap: repeated runs likely reprocess much of the same data."
                )
            elif overlap_ratio > 2:
                duplicate_processing_risk = "medium"
                heuristic_notes.append(
                    "Moderate overlap: consecutive runs may process overlapping result windows."
                )
            else:
                duplicate_processing_risk = "low"
                heuristic_notes.append(
                    "Low overlap: schedule interval is closer to the search lookback window."
                )

        if lookback_minutes >= 1440 and run_interval_minutes <= 5:
            duplicate_processing_risk = "high"
            heuristic_notes.append(
                "Long lookback with very frequent schedule may create duplicate downstream results."
            )

        if lookback_minutes >= 10080 and run_interval_minutes == 1:
            duplicate_processing_risk = "high"
            has_extreme_overlap = True
            heuristic_notes.append(
                "Search runs every minute while scanning a 7-day window; duplicate result amplification risk is very high."
            )

    return {
        "cron_schedule": cron_schedule,
        "earliest_time": earliest_time,
        "latest_time": latest_time,
        "run_interval_minutes": run_interval_minutes,
        "lookback_minutes": lookback_minutes,
        "overlap_ratio": overlap_ratio,
        "duplicate_processing_risk": duplicate_processing_risk,
        "has_extreme_overlap": has_extreme_overlap,
        "heuristic_notes": heuristic_notes,
    }