from app.models import SavedSearch


def normalize_saved_search(raw: dict) -> SavedSearch:
    return SavedSearch(
        name=raw.get("name", ""),
        title=raw.get("title", raw.get("name", "")),
        owner=raw.get("owner", ""),
        app=raw.get("app", ""),
        search=raw.get("search", ""),
        is_scheduled=bool(raw.get("is_scheduled", False)),
        cron_schedule=raw.get("cron_schedule"),
        earliest_time=raw.get("earliest_time"),
        latest_time=raw.get("latest_time"),
        disabled=bool(raw.get("disabled", False)),
        actions=raw.get("actions", []),
        alert_type=raw.get("alert_type"),
    )