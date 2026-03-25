import requests
from requests.auth import HTTPBasicAuth


class SplunkCollector:
    def __init__(self, base_url: str, username: str, password: str, verify_ssl: bool = False):
        self.base_url = base_url.rstrip("/")
        self.auth = HTTPBasicAuth(username, password)
        self.verify_ssl = verify_ssl

    def fetch_saved_searches(self):
        url = f"{self.base_url}/servicesNS/-/-/saved/searches"
        params = {
            "output_mode": "json",
            "count": 0
        }

        resp = requests.get(url, auth=self.auth, params=params, verify=self.verify_ssl, timeout=60)
        resp.raise_for_status()
        data = resp.json()

        entries = data.get("entry", [])
        results = []

        for e in entries:
            content = e.get("content", {})
            acl = e.get("acl", {})
            actions = []

            for k, v in content.items():
                if k.startswith("action.") and str(v) in ("1", "true", "True"):
                    actions.append(k)

            results.append({
                "name": e.get("name", ""),
                "title": e.get("name", ""),
                "owner": acl.get("owner", ""),
                "app": acl.get("app", ""),
                "search": content.get("search", ""),
                "is_scheduled": bool(content.get("is_scheduled", False)),
                "cron_schedule": content.get("cron_schedule"),
                "earliest_time": content.get("dispatch.earliest_time"),
                "latest_time": content.get("dispatch.latest_time"),
                "disabled": bool(content.get("disabled", False)),
                "actions": actions,
                "alert_type": content.get("alert_type"),
            })

        return results