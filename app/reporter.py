import csv
import json
from dataclasses import asdict
from pathlib import Path

def write_json(findings, path="output/latest.json"):
    Path("output").mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump([asdict(x) for x in findings], f,  indent=2)

def write_csv(findings, path="output/latest.csv"):
    Path("output").mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["name", "owner", "app", "risk_score", "risk_level", "reasons", "recommendations"])
        for x in findings:
            writer.writerow([
                x.name,
                x.owner,
                x.app,
                x.risk_score,
                x.risk_level,
                " | ".join(x.reasons),
                " | ".join(x.recommendations),
            ])


def write_markdown(findings, path="output/latest.md"):
    Path("output").mkdir(exist_ok=True)
    lines = ["# Daily Splunk Saved Search Risk Report", ""]
    for x in findings[:20]:
        lines.append(f"## {x.name}")
        lines.append(f"- Owner: {x.owner}")
        lines.append(f"- App: {x.app}")
        lines.append(f"- Risk: {x.risk_score} ({x.risk_level})")
        lines.append(f"- Reasons: {'; '.join(x.reasons)}")
        if x.recommendations:
            lines.append(f"- Recommendations: {'; '.join(x.recommendations)}")
        lines.append("")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))