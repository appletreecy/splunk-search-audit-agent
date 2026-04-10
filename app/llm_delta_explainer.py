import json
import os
from datetime import date, datetime
from typing import Any, Dict, List

from openai import OpenAI

def make_json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): make_json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [make_json_safe(v) for v in value]
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value

class LLMDeltaExplainer:
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY is not set")

        self.model = os.getenv("OPENAI_MODEL", "gpt-5")
        self.client = OpenAI(api_key=api_key)

    def explain_delta_group(
        self,
        saved_search_name: str,
        from_snapshot_date: str,
        to_snapshot_date: str,
        changes: List[Dict[str, Any]],
        old_snapshot: Dict[str, Any],
        new_snapshot: Dict[str, Any],
        derived_signals: Dict[str, Any],
    ) -> Dict[str, Any]:
        payload = {
            "saved_search_name": saved_search_name,
            "from_snapshot_date": from_snapshot_date,
            "to_snapshot_date": to_snapshot_date,
            "changes": make_json_safe(changes),
            "old_snapshot": make_json_safe(old_snapshot),
            "new_snapshot": make_json_safe(new_snapshot),
            "derived_signals": make_json_safe(derived_signals),
        }

        system_prompt = """
You are a Splunk detection engineering and search performance analysis assistant.

You will be given changes detected between two daily snapshots of a Splunk saved search configuration.

Your job is to:
1. Explain clearly what changed.
2. Explain the likely operational impact.
3. Assign a risk level: low, medium, or high.
4. Give practical recommendations.

You must explicitly assess all of the following:
- scheduler load increase or decrease
- detection coverage increase or decrease
- duplicate processing risk caused by overlapping search windows
- duplicate notable/alert/ticket generation risk
- operational labor amplification caused by repeated duplicate results
- enabling/disabling searches
- time range or schedule changes
- whether the search cadence is much shorter than the lookback window
- whether repeated executions may reprocess the same data many times

Examples of important high-risk outcomes include:
- same events being re-alerted repeatedly
- duplicate notable creation
- duplicate tickets/incidents
- repeated analyst triage on the same underlying issue
- labor-intensive downstream cleanup

If derived_signals indicate high overlap or high duplicate processing risk, you must treat duplicate-result risk as a major issue and mention it prominently in both the summary and operational_impact.

If the schedule interval is much shorter than the lookback window, treat duplicate processing risk as a major issue unless there is explicit evidence of deduplication or idempotent downstream handling.

Prioritize practical operational impact over generic wording.

Return ONLY valid JSON with exactly these keys:
{
  "summary": "...",
  "operational_impact": "...",
  "risk_level": "low|medium|high",
  "recommendations": "..."
}
""".strip()

        user_prompt = f"""
Analyze this saved search configuration delta.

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
        except json.JSONDecodeError:
            parsed = {
                "summary": "LLM response was not valid JSON.",
                "operational_impact": raw_text,
                "risk_level": "medium",
                "recommendations": "Review the raw LLM response manually.",
            }

        parsed["raw_llm_response"] = raw_text
        return parsed