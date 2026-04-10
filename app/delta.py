import json
from datetime import date, datetime
from typing import Any, Dict, List


COMPARE_FIELDS = [
    "title",
    "owner",
    "app",
    "search",
    "is_scheduled",
    "cron_schedule",
    "earliest_time",
    "latest_time",
    "disabled",
    "actions_json",
    "alert_type",
]


def make_json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): make_json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [make_json_safe(v) for v in value]
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(
            make_json_safe(value),
            ensure_ascii=False,
            sort_keys=True,
        )
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return str(value)


def diff_snapshots(
    from_snapshot_date: str,
    to_snapshot_date: str,
    old_data: Dict[str, Dict[str, Any]],
    new_data: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    deltas: List[Dict[str, Any]] = []

    old_names = set(old_data.keys())
    new_names = set(new_data.keys())

    added = sorted(new_names - old_names)
    removed = sorted(old_names - new_names)
    common = sorted(old_names & new_names)

    for name in added:
        deltas.append({
            "from_snapshot_date": from_snapshot_date,
            "to_snapshot_date": to_snapshot_date,
            "saved_search_name": name,
            "change_type": "added",
            "field_name": None,
            "old_value": None,
            "new_value": stringify(new_data[name]),
        })

    for name in removed:
        deltas.append({
            "from_snapshot_date": from_snapshot_date,
            "to_snapshot_date": to_snapshot_date,
            "saved_search_name": name,
            "change_type": "removed",
            "field_name": None,
            "old_value": stringify(old_data[name]),
            "new_value": None,
        })

    for name in common:
        old_item = old_data[name]
        new_item = new_data[name]

        if old_item.get("content_hash") == new_item.get("content_hash"):
            continue

        for field in COMPARE_FIELDS:
            old_val = stringify(old_item.get(field))
            new_val = stringify(new_item.get(field))

            if old_val != new_val:
                deltas.append({
                    "from_snapshot_date": from_snapshot_date,
                    "to_snapshot_date": to_snapshot_date,
                    "saved_search_name": name,
                    "change_type": "modified",
                    "field_name": field,
                    "old_value": old_val,
                    "new_value": new_val,
                })

    return deltas