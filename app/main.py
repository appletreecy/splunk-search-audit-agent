from app.collector import SplunkCollector
from app.normalizer import normalize_saved_search
from app.rules import score_search
from app.reporter import write_csv, write_json, write_markdown

def main():
    collector = SplunkCollector(
        base_url="https://localhost:8089",
        username="admin",
        password="password123",
        verify_ssl=False,
    )

    raw_items = collector.fetch_saved_searches()
    searches = [normalize_saved_search(x) for x in raw_items]
    findings = [score_search(s) for s in searches]
    findings.sort(key=lambda x: x.risk_score, reverse=True)

    write_json(findings)
    write_csv(findings)
    write_markdown(findings)

    print(f" Analyzed {len(findings)} saved searches.")

if __name__ == "__main__":
    main()