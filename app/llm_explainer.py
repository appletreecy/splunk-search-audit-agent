import json
import os
from typing import Any, Dict

from openai import OpenAI

class LLMExplainer:
    def __init__(self) -> None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not set")

        self.client = OpenAI(api_key=api_key)
        self.model = os.getenv("OPENAI_MODEL", "gpt-5")

    def build_prompt(self, saved_search, finding) -> str:
            return f"""
    You are a Splunk saved search performance reviewer.

    Your task is to explain an EXISTING rule-based finding.
    You must NOT change the numeric score or risk level.
    You must NOT invent runtime evidence, scheduler failures, skipped runs, CPU usage, or Splunk settings not provided below.
    Only use the information provided.

    Saved Search:
    - Name: {saved_search.name}
    - Title: {saved_search.title}
    - App: {saved_search.app}
    - Owner: {saved_search.owner}
    - Is Scheduled: {saved_search.is_scheduled}
    - Cron Schedule: {saved_search.cron_schedule}
    - Earliest Time: {saved_search.earliest_time}
    - Latest Time: {saved_search.latest_time}
    - Disabled: {saved_search.disabled}
    - Alert Type: {saved_search.alert_type}
    - Actions: {saved_search.actions}

    Search SPL:
    {saved_search.search}

    Rule-Based Finding:
    - Risk Score: {finding.risk_score}
    - Risk Level: {finding.risk_level}
    - Reasons: {finding.reasons}
    - Recommendations: {finding.recommendations}

    Return ONLY valid JSON with exactly these keys:
    {{
      "summary": "short plain-English explanation",
      "likely_impact": "short cautious statement about possible impact",
      "suggestions": ["suggestion 1", "suggestion 2"]
    }}

    Rules:
    - summary: max 80 words
    - likely_impact: max 80 words
    - suggestions: 2 to 4 concise items
    - be conservative and precise
    - do not use markdown
    - do not include any extra keys
    """

    def _extract_text(self, response: Any) -> str:
        if hasattr(response, "output_text") and response.output_text:
            return response.output_text.strip()

        try:
            parts = []
            for item in getattr(response, "output", []):
                for content in getattr(item, "content", []):
                    text = getattr(content, "text", None)
                    if text:
                        parts.append(text)
            return "\n".join(parts).strip()
        except Exception:
            return ""

    def _normalize_result(self, raw_text: str) -> Dict[str, Any]:
        raw_text = raw_text.strip()

        try:
            data = json.loads(raw_text)
            if not isinstance(data, dict):
                raise ValueError("LLM output is not a JSON object")
        except Exception:
            return {
                "summary": raw_text[:500] if raw_text else "No explanation returned",
                "likely_impact": "",
                "suggestions": [],
            }

        summary = str(data.get("summary", "")).strip()
        likely_impact = str(data.get("likely_impact", "")).strip()

        suggestions = data.get("suggestions", [])
        if not isinstance(suggestions, list):
            suggestions = []

        cleaned_suggestions = []
        for item in suggestions:
            text = str(item).strip()
            if text:
                cleaned_suggestions.append(text)

        # Dedupe while perserving order
        cleaned_suggestions = list(dict.fromkeys(cleaned_suggestions))[:4]

        return {
            "summary": summary,
            "likely_impact": likely_impact,
            "suggestions": cleaned_suggestions,
        }

    def explain(self, saved_search, finding) -> Dict[str, Any]:
        prompt = self.build_prompt(saved_search, finding)

        response = self.client.responses.create(
            model=self.model,
            input=prompt,
        )

        text = self._extract_text(response)
        return self._normalize_result(text)