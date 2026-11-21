"""Read-only Jira client. Works with Jira Cloud (e-mail + API token) and
Jira Server / Data Center (Personal Access Token)."""
import re

import httpx

from .config import settings

ISSUE_KEY_RE = re.compile(r"^[A-Z][A-Z0-9_]{1,19}-\d{1,8}$")


class JiraError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


def is_configured() -> bool:
    return bool(settings.jira_base_url and settings.jira_api_token)


def normalise_key(raw: str) -> str:
    key = raw.strip().upper()
    if not ISSUE_KEY_RE.match(key):
        raise JiraError(
            "That does not look like a Jira story key. Use the form ABC-123.", status=400
        )
    return key


def get_story(raw_key: str) -> dict:
    key = normalise_key(raw_key)
    if not is_configured():
        raise JiraError(
            "Jira is not connected yet. Add JIRA_BASE_URL and JIRA_API_TOKEN to backend/.env.",
            status=503,
        )

    if settings.jira_email:  # Jira Cloud: basic auth with e-mail + API token
        auth, headers = (settings.jira_email, settings.jira_api_token), {}
    else:  # Server / Data Center: bearer Personal Access Token
        auth, headers = None, {"Authorization": f"Bearer {settings.jira_api_token}"}

    url = f"{settings.jira_base_url}/rest/api/2/issue/{key}"
    try:
        resp = httpx.get(
            url,
            params={"fields": "summary,description,status,issuetype,assignee,priority"},
            auth=auth,
            headers={"Accept": "application/json", **headers},
            timeout=30,
        )
    except httpx.HTTPError as exc:
        raise JiraError(f"Could not reach Jira: {exc.__class__.__name__}.") from exc

    if resp.status_code == 404:
        raise JiraError(f"Story {key} was not found (or you do not have access to it).", 404)
    if resp.status_code in (401, 403):
        raise JiraError("Jira rejected the credentials in backend/.env.", 502)
    if resp.status_code != 200:
        raise JiraError(f"Jira returned an error ({resp.status_code}).", 502)

    fields = resp.json().get("fields", {}) or {}

    def name(field: str, attr: str = "name") -> str:
        return ((fields.get(field) or {}).get(attr)) or ""

    return {
        "key": key,
        "summary": fields.get("summary") or "",
        "description": fields.get("description") or "",
        "status": name("status"),
        "issue_type": name("issuetype"),
        "priority": name("priority"),
        "assignee": name("assignee", "displayName"),
        "url": f"{settings.jira_base_url}/browse/{key}",
    }
