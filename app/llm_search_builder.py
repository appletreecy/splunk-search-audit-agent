import json
import os
from datetime import date, datetime
from typing import Any, Dict

from openai import OpenAI


def make_json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): make_json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [make_json_safe(v) for v in value]
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


class LLMSavedSearchBuilder:
    def __init__(self) -> None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY is not set")

        self.model = os.getenv("OPENAI_MODEL", "gpt-5")
        self.client = OpenAI(api_key=api_key)

    def build_safer_search(
        self,
        original_search_name: str,
        original_snapshot: Dict[str, Any],
        llm_analysis: Dict[str, Any],
    ) -> Dict[str, Any]:
        payload = {
            "original_search_name": original_search_name,
            "original_snapshot": make_json_safe(original_snapshot),
            "llm_analysis": make_json_safe(llm_analysis),
        }

        system_prompt = """
You are a Splunk saved search tuning assistant.

You will be given:
- the original saved search configuration
- the AI analysis of why it is risky

Your job is to propose a SAFER replacement saved search configuration.

Requirements:
1. Keep the search intent as similar as possible.
2. Reduce risk such as duplicate processing, excessive overlap, excessive scheduler load, or poor operational behavior.
3. Return a NEW saved search configuration, not prose.
4. Prefer safer scheduling and narrower lookback windows where appropriate.
5. If duplicate-result risk is high, reduce overlap aggressively.
6. The generated search should be safe for human review:
   - disabled by default
   - actions empty unless clearly needed
7. Do not invent Splunk action fields.
8. Only return these fields:
   - search
   - cron_schedule
   - earliest_time
   - latest_time
   - is_scheduled
   - disabled
   - actions
   - alert_type
   - description
9. Keep the SPL valid Splunk SPL. Do not wrap it in markdown.
10. If the original search is already reasonably safe, still return a conservative reviewable version.

Guidance:
- If a search runs very frequently over a long lookback window, reduce overlap.
- If duplicate-result risk is high, prefer widening the schedule interval and/or shrinking the lookback.
- Keep actions empty by default for review safety.
- Keep disabled=true by default for review safety.
- Do not add fields outside the required JSON schema.

Return ONLY valid JSON with exactly these keys:
{
  "search": "...",
  "cron_schedule": "...",
  "earliest_time": "...",
  "latest_time": "...",
  "is_scheduled": true,
  "disabled": true,
  "actions": [],
  "alert_type": "...",
  "description": "..."
}
""".strip()

        user_prompt = f"""
Generate a safer replacement saved search configuration.

Input JSON:
{json.dumps(payload, ensure_ascii=False, indent=2, default=str)}
""".strip()

        response = self.client.responses.create(
            model=self.model,
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )

        raw_text = response.output_text.strip()

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as e:
            raise ValueError(
                f"LLM builder did not return valid JSON. Raw response: {raw_text}"
            ) from e

        return self._normalize_output(parsed, raw_text)

    def _normalize_output(self, parsed: Dict[str, Any], raw_text: str) -> Dict[str, Any]:
        required_keys = {
            "search",
            "cron_schedule",
            "earliest_time",
            "latest_time",
            "is_scheduled",
            "disabled",
            "actions",
            "description",
        }

        missing = required_keys - set(parsed.keys())
        if missing:
            raise ValueError(
                f"LLM builder response is missing required keys: {sorted(missing)}. "
                f"Raw response: {raw_text}"
            )

        result: Dict[str, Any] = {}

        result["search"] = str(parsed.get("search", "")).strip()
        if not result["search"]:
            raise ValueError(f"LLM builder returned empty search. Raw response: {raw_text}")

        result["cron_schedule"] = str(parsed.get("cron_schedule", "") or "").strip()
        result["earliest_time"] = str(parsed.get("earliest_time", "") or "").strip()
        result["latest_time"] = str(parsed.get("latest_time", "") or "").strip()

        result["is_scheduled"] = bool(parsed.get("is_scheduled", True))
        result["disabled"] = bool(parsed.get("disabled", True))

        actions = parsed.get("actions", [])
        if isinstance(actions, list):
            result["actions"] = [str(x).strip() for x in actions if str(x).strip()]
        elif actions:
            result["actions"] = [str(actions).strip()]
        else:
            result["actions"] = []

        alert_type = parsed.get("alert_type")
        result["alert_type"] = str(alert_type).strip() if alert_type is not None else ""

        description = parsed.get("description")
        result["description"] = str(description).strip() if description is not None else ""

        return result