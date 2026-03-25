def build_prompt(saved_search, finding):
    return f"""
You are a Splunk performance reviewer.

Saved search:
Name: {saved_search.name}
App: {saved_search.app}
Owner: {saved_search.owner}
Cron: {saved_search.cron_schedule}
Earliest: {saved_search.earliest_time}
Latest: {saved_search.latest_time}
Search:
{saved_search.search}

Rule-based findings:
Risk score: {finding.risk_score}
Risk level: {finding.risk_level}
Reasons: {finding.reasons}
Recommendations: {finding.recommendations}

Write:
1. a short explanation of why this search may be aggressive
2. safer optimization suggestions
3. do not invent Splunk fields or settings
"""