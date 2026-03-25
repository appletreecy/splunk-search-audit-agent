from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class SavedSearch:
    name: str
    title: str
    owner: str
    app: str
    search: str
    is_scheduled: bool
    cron_schedule: Optional[str] = None
    earliest_time: Optional[str] = None
    latest_time: Optional[str] = None
    disabled: bool = False
    actions: List[str] = field(default_factory=list)
    alert_type: Optional[str] = None


@dataclass
class Finding:
    name: str
    owner: str
    app: str
    risk_score: int
    risk_level: str
    reasons: List[str]
    recommendations: List[str]
    llm_summary: Optional[str] = None
    llm_impact: Optional[str] = None
    llm_suggestions: List[str] = field(default_factory=list)