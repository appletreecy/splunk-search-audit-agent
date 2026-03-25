from pathlib import Path
from dotenv import load_dotenv

from app.collector import SplunkCollector
from app.normalizer import normalize_saved_search
from app.rules import score_search
from app.reporter import write_csv, write_json, write_markdown
from app.llm_explainer import LLMExplainer

import os

# Load env file from app/.env
ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(str(ENV_PATH))

def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ("true", "t", "yes", "1", "on", "y")

def env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default

def should_send_to_llm(saved_search, finding, min_score: int) -> bool:
    # testing filter: only send searches whose name contains "scao_notable"
    name = (saved_search.name or "").lower()
    if "scao_notable" not in name:
        return False

    return finding.risk_score >= min_score

def apply_llm_explanations(search_finding_pairs):
    enable_llm = env_bool("ENABLE_LLM_EXPLANATIONS", True)
    if not enable_llm:
        print("LLM explanation not enabled")
        return

    top_n = env_int("TOP_N", 10)
    min_score = env_int("MIN_SCORE", 0)

    candidates = [
        (saved_search, finding)
        for saved_search, finding in search_finding_pairs
        if should_send_to_llm(saved_search, finding, min_score)
    ]

    if not candidates:
        print('No findings matched the LLM filter for name containing "scao_notable".')
        return

    explainer = LLMExplainer()

    for idx, (saved_search, finding) in enumerate(candidates[:top_n], start=1):
        print(
            f"[LLM] Explaining {idx}/{min(len(candidates), top_n)}: "
            f"{finding.name} (score={finding.risk_score})"
        )
        try:
            result = explainer.explain(saved_search, finding)
            finding.llm_summary = result.get("summary", "")
            finding.llm_impact = result.get("likely_impact", "")
            finding.llm_suggestions = result.get("suggestions", [])
        except Exception as e:
            finding.llm_summary = f"LLM explanation failed: {e}"
            finding.llm_impact = ""
            finding.llm_suggestions = []



def main():
    collector = SplunkCollector(
        base_url=os.getenv("SPLUNK_BASE_URL", "https://localhost:8089"),
        username=os.getenv("SPLUNK_USERNAME", "admin"),
        password=os.getenv("SPLUNK_PASSWORD", "changeme"),
        verify_ssl=env_bool("SPLUNK_VERIFY_SSL", False),
    )

    raw_items = collector.fetch_saved_searches()
    searches = [normalize_saved_search(x) for x in raw_items]

    search_finding_pairs = []
    for saved_search in searches:
        finding = score_search(saved_search)
        search_finding_pairs.append((saved_search, finding))

    search_finding_pairs.sort(key=lambda pair: pair[1].risk_score, reverse=True)

    apply_llm_explanations(search_finding_pairs)

    final_findings = [finding for _, finding in search_finding_pairs]

    write_json(final_findings)
    write_csv(final_findings)
    write_markdown(final_findings)

    print(f" Analyzed {len(final_findings)} saved searches.")

if __name__ == "__main__":
    main()