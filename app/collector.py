from dataclasses import dataclass, field
from typing import List, Optional
import os

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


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


class SplunkCollector:
    def __init__(self, base_url: str, username: str, password: str, verify_ssl: bool = False):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.verify_ssl = verify_ssl

    def get_saved_searches(self) -> List[SavedSearch]:
        url = f"{self.base_url}/servicesNS/-/-/saved/searches"
        params = {
            "output_mode": "json",
            "count": 0,
        }

        response = requests.get(
            url,
            params=params,
            auth=(self.username, self.password),
            verify=self.verify_ssl,
            timeout=30,
        )
        response.raise_for_status()

        data = response.json()
        entries = data.get("entry", [])

        results: List[SavedSearch] = []

        for entry in entries:
            name = entry.get("name", "")
            acl = entry.get("acl", {}) or {}
            content = entry.get("content", {}) or {}

            title = content.get("description") or name
            owner = acl.get("owner", "")
            app = acl.get("app", "")
            search = content.get("search", "") or ""

            is_scheduled = self._to_bool(content.get("is_scheduled", False))
            cron_schedule = content.get("cron_schedule")
            earliest_time = content.get("dispatch.earliest_time")
            latest_time = content.get("dispatch.latest_time")
            disabled = self._to_bool(content.get("disabled", False))

            actions = self._extract_actions(content)
            alert_type = content.get("alert_type")

            results.append(
                SavedSearch(
                    name=name,
                    title=title,
                    owner=owner,
                    app=app,
                    search=search,
                    is_scheduled=is_scheduled,
                    cron_schedule=cron_schedule,
                    earliest_time=earliest_time,
                    latest_time=latest_time,
                    disabled=disabled,
                    actions=actions,
                    alert_type=alert_type,
                )
            )

        return results

    def saved_search_exists(self, name: str, owner: str = "nobody", app: str = "search") -> bool:
        from urllib.parse import quote
        encoded_name = quote(name, safe="")
        url = f"{self.base_url}/servicesNS/{owner}/{app}/saved/searches/{encoded_name}"
        response = requests.get(
            url,
            params={"output_mode": "json"},
            auth=(self.username, self.password),
            verify=self.verify_ssl,
            timeout=30,
        )
        if response.status_code == 404:
            return False
        response.raise_for_status()
        return True

    def create_saved_search(
        self,
        name: str,
        search: str,
        app: str = "search",
        owner: str = "nobody",
        cron_schedule: str | None = None,
        earliest_time: str | None = None,
        latest_time: str | None = None,
        is_scheduled: bool = True,
        disabled: bool = True,
        actions: list[str] | None = None,
        description: str | None = None,
        alert_type: str | None = None,
        correlationsearch_enabled: bool = False,
        correlationsearch_label: str | None = None,
        notable_enabled: bool = False,
        notable_rule_title: str | None = None,
        notable_rule_description: str | None = None,
        notable_security_domain: str | None = None,
        notable_severity: str | None = None,
    ):
        url = f"{self.base_url}/servicesNS/{owner}/{app}/saved/searches"
        payload = {
            "name": name,
            "search": search,
            "is_scheduled": "1" if is_scheduled else "0",
            "disabled": "1" if disabled else "0",
        }
        if cron_schedule:
            payload["cron_schedule"] = cron_schedule
        if earliest_time is not None:
            payload["dispatch.earliest_time"] = earliest_time
        if latest_time is not None:
            payload["dispatch.latest_time"] = latest_time
        if actions :
            payload["actions"] = ",".join(actions)
        if description:
            payload["description"] = description
        if alert_type:
            payload["alert_type"] = alert_type
        if correlationsearch_enabled:
            payload["action.correlationsearch.enabled"] = "1"
        if correlationsearch_label:
            payload["action.correlationsearch.label"] = correlationsearch_label
        if notable_enabled:
            payload["action.notable"] = "1"
        if notable_rule_title:
            payload["action.notable.param.rule_title"] = notable_rule_title
        if notable_rule_description:
            payload["action.notable.param.rule_description"] = notable_rule_description
        if notable_security_domain:
            payload["action.notable.param.security_domain"] = notable_security_domain
        if notable_severity:
            payload["action.notable.param.severity"] = notable_severity
        response = requests.post(
            url,
            data=payload,
            auth=(self.username, self.password),
            verify=self.verify_ssl,
            timeout=30,
        )
        if not response.ok:
            raise requests.HTTPError(
                f"HTTP {response.status_code} creating correlation saved search. Response body: {response.text}",
                response=response,
            )
        return response.text

    def update_saved_search(
        self,
        name: str,
        search: str | None = None,
        app: str = "search",
        owner: str = "nobody",
        cron_schedule: str | None = None,
        earliest_time: str | None = None,
        latest_time: str | None = None,
        is_scheduled: bool | None = None,
        disabled: bool | None = None,
        actions: list[str] | None = None,
        description: str | None = None,
        alert_type: str | None = None,
        correlationsearch_enabled: bool | None = None,
        correlationsearch_label: str | None = None,
        notable_enabled: bool | None = None,
        notable_rule_title: str | None = None,
        notable_rule_description: str | None = None,
        notable_security_domain: str | None = None,
        notable_severity: str | None = None,
    ):
        from urllib.parse import quote
        encoded_name = quote(name, safe="")
        url = f"{self.base_url}/servicesNS/{owner}/{app}/saved/searches/{encoded_name}"
        payload = {}

        if search is not None:
            payload["search"] = search
        if is_scheduled is not None:
            payload["is_scheduled"] = "1" if is_scheduled else "0"
        if disabled is not None:
            payload["disabled"] = "1" if disabled else "0"
        if cron_schedule:
            payload["cron_schedule"] = cron_schedule
        if earliest_time is not None:
            payload["dispatch.earliest_time"] = earliest_time
        if latest_time is not None:
            payload["dispatch.latest_time"] = latest_time
        if actions is not None:
            payload["actions"] = ",".join(actions)
        if description:
            payload["description"] = description
        if alert_type:
            payload["alert_type"] = alert_type
        if correlationsearch_enabled is not None:
            payload["action.correlationsearch.enabled"] = "1" if correlationsearch_enabled else "0"
        if correlationsearch_label:
            payload["action.correlationsearch.label"] = correlationsearch_label
        if notable_enabled is not None:
            payload["action.notable"] = "1" if notable_enabled else "0"
        if notable_rule_title:
            payload["action.notable.param.rule_title"] = notable_rule_title
        if notable_rule_description:
            payload["action.notable.param.rule_description"] = notable_rule_description
        if notable_security_domain:
            payload["action.notable.param.security_domain"] = notable_security_domain
        if notable_severity:
            payload["action.notable.param.severity"] = notable_severity
        response = requests.post(
            url,
            data=payload,
            auth=(self.username, self.password),
            verify=self.verify_ssl,
            timeout=30,
        )
        
        if not response.ok:
            raise requests.HTTPError(
                f"HTTP {response.status_code} updating saved search. Response body: {response.text}",
                response=response,
            )
        return response.text

    @staticmethod
    def _to_bool(value) -> bool:
        if isinstance(value, bool):
            return value
        if value is None:
            return False
        return str(value).strip().lower() in {"1", "true", "t", "yes", "y", "on"}

    @staticmethod
    def _extract_actions(content: dict) -> List[str]:
        actions_raw = content.get("actions")
        if not actions_raw:
            return []

        if isinstance(actions_raw, list):
            return [str(x).strip() for x in actions_raw if str(x).strip()]

        return [x.strip() for x in str(actions_raw).split(",") if x.strip()]

