import os
from datetime import datetime

import requests
from dotenv import load_dotenv

from app.collector import SplunkCollector
from app.database import (
    delete_deltas_for_to_snapshot_date,
    delete_llm_analysis_for_to_snapshot_date,
    delete_snapshot_for_date,
    get_delta_rows_by_to_snapshot_date,
    get_high_risk_llm_analysis_rows_by_snapshot_date,
    get_previous_snapshot_date,
    get_snapshot_by_date,
    get_snapshot_row_by_date_and_name,
    init_db,
    insert_delta_rows,
    insert_llm_analysis_rows,
    insert_saved_search_snapshots,
    insert_snapshot_run,
    test_connection,
)
from app.delta import diff_snapshots
from app.llm_delta_explainer import LLMDeltaExplainer
from app.llm_search_builder import LLMSavedSearchBuilder
from app.risk_signals import calculate_overlap_signals


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "t", "yes", "y", "on")


def group_deltas_by_saved_search(delta_rows, old_data, new_data):
    grouped = {}

    for row in delta_rows:
        name = row["saved_search_name"]
        grouped.setdefault(
            name,
            {
                "from_snapshot_date": str(row["from_snapshot_date"]),
                "to_snapshot_date": str(row["to_snapshot_date"]),
                "changes": [],
                "old_snapshot": old_data.get(name, {}),
                "new_snapshot": new_data.get(name, {}),
            },
        )

        grouped[name]["changes"].append(
            {
                "change_type": row["change_type"],
                "field_name": row["field_name"],
                "old_value": row["old_value"],
                "new_value": row["new_value"],
            }
        )

    return grouped


def build_generated_search_name(
    original_name: str,
    suffix: str = "_buildbyllmagent",
) -> str:
    marker = " - Rule"
    if original_name.endswith(marker):
        base = original_name[: -len(marker)]
        return f"{base}{suffix}{marker}"
    return f"{original_name}{suffix}"


def normalize_generated_search_config(suggestion: dict) -> dict:
    result = {}

    result["search"] = str(suggestion.get("search", "")).strip()
    if not result["search"]:
        raise ValueError("Generated search is empty")

    cron = suggestion.get("cron_schedule")
    result["cron_schedule"] = str(cron).strip() if cron else "0 2 * * *"

    earliest = suggestion.get("earliest_time")
    result["earliest_time"] = str(earliest).strip() if earliest else "-15m"

    latest = suggestion.get("latest_time")
    result["latest_time"] = str(latest).strip() if latest else "now"

    result["is_scheduled"] = bool(suggestion.get("is_scheduled", True))
    result["disabled"] = True
    result["actions"] = []

    desc = suggestion.get("description")
    result["description"] = str(desc).strip() if desc else ""

    return result


def run_agent_pipeline() -> dict:
    load_dotenv("app/.env")

    snapshot_date = os.getenv("SNAPSHOT_DATE") or datetime.now().strftime("%Y-%m-%d")
    search_name_filter = os.getenv("SEARCH_NAME_FILTER", "").strip()
    source_label = os.getenv("SOURCE_LABEL", "local_splunk")
    verify_ssl = env_bool("VERIFY_SSL", False)
    enable_llm_delta_analysis = env_bool("ENABLE_LLM_DELTA_ANALYSIS", True)
    debug_signals = env_bool("DEBUG_DERIVED_SIGNALS", False)

    enable_build_safe_search = env_bool("ENABLE_BUILD_SAFE_SEARCH", False)
    safe_search_suffix = os.getenv("SAFE_SEARCH_SUFFIX", "_buildbyllmagent")
    safe_search_default_disabled = env_bool("SAFE_SEARCH_DEFAULT_DISABLED", True)
    safe_search_target_app = os.getenv(
        "SAFE_SEARCH_TARGET_APP",
        "SplunkEnterpriseSecuritySuite",
    )
    safe_search_target_owner = os.getenv("SAFE_SEARCH_TARGET_OWNER", "nobody")
    safe_search_enable_notable = env_bool("SAFE_SEARCH_ENABLE_NOTABLE", True)
    safe_search_notable_security_domain = os.getenv(
        "SAFE_SEARCH_NOTABLE_SECURITY_DOMAIN",
        "threat",
    )
    safe_search_notable_severity = os.getenv(
        "SAFE_SEARCH_NOTABLE_SEVERITY",
        "medium",
    )

    result_payload = {
        "snapshot_date": snapshot_date,
        "previous_snapshot_date": None,
        "total_saved_searches": 0,
        "added_count": 0,
        "removed_count": 0,
        "modified_count": 0,
        "llm_analysis_rows_inserted": 0,
        "high_risk_count": 0,
        "rebuilt_searches": [],
        "message": "",
    }

    print("Step 5: initialize database")
    init_db()

    print("Step 5: test database connection")
    test_connection()

    print("Step 5: connect to Splunk and collect saved searches")
    collector = SplunkCollector(
        base_url=os.getenv("SPLUNK_BASE_URL"),
        username=os.getenv("SPLUNK_USERNAME"),
        password=os.getenv("SPLUNK_PASSWORD"),
        verify_ssl=verify_ssl,
    )

    try:
        saved_searches = collector.get_saved_searches()
    except requests.RequestException as e:
        print(f"Failed to fetch saved searches from Splunk: {e}")
        raise

    if search_name_filter:
        saved_searches = [
            s for s in saved_searches if search_name_filter.lower() in (s.name or "").lower()
        ]

    result_payload["total_saved_searches"] = len(saved_searches)

    print(f"Collected {len(saved_searches)} saved searches for snapshot date {snapshot_date}")

    print(f"Step 5: create snapshot run for {snapshot_date}")
    run_id = insert_snapshot_run(
        snapshot_date=snapshot_date,
        total_count=len(saved_searches),
        source_label=source_label,
    )

    print(f"Step 5: refresh snapshot rows for {snapshot_date}")
    delete_snapshot_for_date(snapshot_date)

    print("Step 5: insert saved search snapshots")
    insert_saved_search_snapshots(
        run_id=run_id,
        snapshot_date=snapshot_date,
        saved_searches=saved_searches,
    )

    print("Step 5: find previous snapshot date")
    previous_snapshot_date = get_previous_snapshot_date(snapshot_date)
    result_payload["previous_snapshot_date"] = previous_snapshot_date

    if not previous_snapshot_date:
        result_payload["message"] = (
            "No previous snapshot found. Snapshot saved, but no delta, "
            "LLM analysis, or safe-search rebuild was generated yet."
        )
        print(result_payload["message"])
        return result_payload

    print(f"Step 5: comparing {previous_snapshot_date} -> {snapshot_date}")

    old_data = get_snapshot_by_date(previous_snapshot_date)
    new_data = get_snapshot_by_date(snapshot_date)

    delta_rows = diff_snapshots(
        from_snapshot_date=previous_snapshot_date,
        to_snapshot_date=snapshot_date,
        old_data=old_data,
        new_data=new_data,
    )

    print(f"Step 5: generated {len(delta_rows)} delta rows")

    delete_deltas_for_to_snapshot_date(snapshot_date)
    insert_delta_rows(delta_rows)

    added_count = sum(1 for r in delta_rows if r["change_type"] == "added")
    removed_count = sum(1 for r in delta_rows if r["change_type"] == "removed")
    modified_count = sum(1 for r in delta_rows if r["change_type"] == "modified")

    result_payload["added_count"] = added_count
    result_payload["removed_count"] = removed_count
    result_payload["modified_count"] = modified_count

    print(f"Added searches: {added_count}")
    print(f"Removed searches: {removed_count}")
    print(f"Modified field changes: {modified_count}")

    if not enable_llm_delta_analysis:
        result_payload["message"] = "LLM delta analysis is disabled."
        print(result_payload["message"])
        return result_payload

    if not delta_rows:
        result_payload["message"] = "No delta rows found. Nothing to analyze with LLM."
        print(result_payload["message"])
        return result_payload

    print("Step 5: load delta rows for LLM analysis")
    stored_delta_rows = get_delta_rows_by_to_snapshot_date(snapshot_date)
    grouped = group_deltas_by_saved_search(stored_delta_rows, old_data, new_data)
    print(f"Step 5: grouped delta rows into {len(grouped)} changed saved searches")

    explainer = LLMDeltaExplainer()
    llm_rows = []

    for saved_search_name, payload in grouped.items():
        print(f"Analyzing changes for: {saved_search_name}")

        derived_signals = calculate_overlap_signals(
            payload["old_snapshot"],
            payload["new_snapshot"],
        )
        if debug_signals:
            print(f"Derived signals for {saved_search_name}: {derived_signals}")

        try:
            explain_result = explainer.explain_delta_group(
                saved_search_name=saved_search_name,
                from_snapshot_date=payload["from_snapshot_date"],
                to_snapshot_date=payload["to_snapshot_date"],
                changes=payload["changes"],
                old_snapshot=payload["old_snapshot"],
                new_snapshot=payload["new_snapshot"],
                derived_signals=derived_signals,
            )
        except Exception as e:
            explain_result = {
                "summary": f"LLM analysis failed for {saved_search_name}.",
                "operational_impact": str(e),
                "risk_level": "medium",
                "recommendations": "Review this saved search delta manually.",
                "raw_llm_response": str(e),
            }

        llm_rows.append(
            {
                "from_snapshot_date": payload["from_snapshot_date"],
                "to_snapshot_date": payload["to_snapshot_date"],
                "saved_search_name": saved_search_name,
                "summary": explain_result.get("summary", ""),
                "operational_impact": explain_result.get("operational_impact"),
                "risk_level": explain_result.get("risk_level"),
                "recommendations": explain_result.get("recommendations"),
                "raw_llm_response": explain_result.get("raw_llm_response"),
            }
        )

    delete_llm_analysis_for_to_snapshot_date(snapshot_date)
    insert_llm_analysis_rows(llm_rows)

    result_payload["llm_analysis_rows_inserted"] = len(llm_rows)

    print("Step 5 completed successfully")
    print(f"LLM analysis rows inserted: {len(llm_rows)}")

    if not enable_build_safe_search:
        result_payload["message"] = "Audit completed successfully. Safe search build step is disabled."
        print(result_payload["message"])
        return result_payload

    print("Step 6: find high-risk searches for safe rebuild")
    high_risk_rows = get_high_risk_llm_analysis_rows_by_snapshot_date(snapshot_date)
    result_payload["high_risk_count"] = len(high_risk_rows)
    print(f"High-risk searches to rebuild: {len(high_risk_rows)}")

    if not high_risk_rows:
        result_payload["message"] = "Audit completed successfully. No high-risk searches found for safe rebuild."
        print(result_payload["message"])
        return result_payload

    builder = LLMSavedSearchBuilder()

    for row in high_risk_rows:
        original_name = row["saved_search_name"]
        new_name = build_generated_search_name(original_name, safe_search_suffix)

        original_snapshot = get_snapshot_row_by_date_and_name(snapshot_date, original_name)
        if not original_snapshot:
            print(f"Skipping {original_name}: snapshot row not found.")
            continue

        llm_analysis_payload = {
            "summary": row.get("summary"),
            "operational_impact": row.get("operational_impact"),
            "risk_level": row.get("risk_level"),
            "recommendations": row.get("recommendations"),
            "raw_llm_response": row.get("raw_llm_response"),
        }

        print(f"Building safer search for: {original_name} -> {new_name}")

        try:
            suggestion = builder.build_safer_search(
                original_search_name=original_name,
                original_snapshot=original_snapshot,
                llm_analysis=llm_analysis_payload,
            )
            normalized = normalize_generated_search_config(suggestion)
        except Exception as e:
            print(f"Failed to build safer search for {original_name}: {e}")
            continue

        description_prefix = (
            f"LLM-generated safer ES correlation search variant of {original_name}. "
            f"Review before enabling in production. "
        )
        description = description_prefix + normalized["description"]

        disabled_value = True if safe_search_default_disabled else normalized["disabled"]

        try:
            exists = collector.saved_search_exists(
                new_name,
                owner=safe_search_target_owner,
                app=safe_search_target_app,
            )

            if exists:
                collector.update_saved_search(
                    name=new_name,
                    search=normalized["search"],
                    app=safe_search_target_app,
                    owner=safe_search_target_owner,
                    cron_schedule=normalized["cron_schedule"],
                    earliest_time=normalized["earliest_time"],
                    latest_time=normalized["latest_time"],
                    is_scheduled=normalized["is_scheduled"],
                    disabled=disabled_value,
                    actions=[],
                    description=description,
                    correlationsearch_enabled=True,
                    correlationsearch_label=new_name,
                )
                print(f"Updated ES correlation search: {new_name}")
            else:
                collector.create_saved_search(
                    name=new_name,
                    search=normalized["search"],
                    app=safe_search_target_app,
                    owner=safe_search_target_owner,
                    cron_schedule=normalized["cron_schedule"],
                    earliest_time=normalized["earliest_time"],
                    latest_time=normalized["latest_time"],
                    is_scheduled=normalized["is_scheduled"],
                    disabled=disabled_value,
                    actions=[],
                    description=description,
                    correlationsearch_enabled=True,
                    correlationsearch_label=new_name,
                )
                print(f"Created ES correlation search: {new_name}")

            if safe_search_enable_notable:
                collector.update_saved_search(
                    name=new_name,
                    app=safe_search_target_app,
                    owner=safe_search_target_owner,
                    actions=["notable"],
                    notable_enabled=True,
                    notable_rule_title=new_name,
                    notable_rule_description=description,
                    notable_security_domain=safe_search_notable_security_domain,
                    notable_severity=safe_search_notable_severity,
                )
                print(f"Enabled notable settings for: {new_name}")

            result_payload["rebuilt_searches"].append(
                {
                    "original_name": original_name,
                    "new_name": new_name,
                    "status": "success",
                }
            )

        except Exception as e:
            print(f"Failed to create/update ES correlation search {new_name}: {e}")
            result_payload["rebuilt_searches"].append(
                {
                    "original_name": original_name,
                    "new_name": new_name,
                    "status": "failed",
                    "error": str(e),
                }
            )

    result_payload["message"] = "Audit completed successfully."
    return result_payload