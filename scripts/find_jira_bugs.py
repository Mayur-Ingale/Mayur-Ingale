"""
Script to find all open bugs in JIRA project CXREC.

Required environment variables:
  JIRA_BASE_URL  - Base URL of the JIRA instance (e.g. https://your-org.atlassian.net)
  JIRA_USER      - JIRA user email address
  JIRA_API_TOKEN - JIRA API token (generated at https://id.atlassian.com/manage-profile/security/api-tokens)
"""

import json
import os
import sys
import urllib.request
import urllib.parse
import base64


def get_open_bugs(base_url: str, user: str, api_token: str) -> list[dict]:
    """Fetch all open bugs in JIRA project CXREC using pagination."""
    credentials = base64.b64encode(f"{user}:{api_token}".encode()).decode()
    headers = {
        "Authorization": f"Basic {credentials}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    jql = "project = CXREC AND issuetype = Bug AND statusCategory != Done"
    fields = "summary,status,priority,assignee,created,updated"
    max_results = 100
    start_at = 0
    bugs: list[dict] = []

    while True:
        params = urllib.parse.urlencode(
            {
                "jql": jql,
                "fields": fields,
                "maxResults": max_results,
                "startAt": start_at,
            }
        )
        url = f"{base_url.rstrip('/')}/rest/api/2/search?{params}"
        request = urllib.request.Request(url, headers=headers)

        try:
            with urllib.request.urlopen(request) as response:
                data = json.loads(response.read().decode())
        except urllib.error.HTTPError as exc:
            print(
                f"HTTP error {exc.code} ({exc.reason}) when querying {url}. "
                "Please verify JIRA_BASE_URL, JIRA_USER, and JIRA_API_TOKEN.",
                file=sys.stderr,
            )
            sys.exit(1)
        except urllib.error.URLError as exc:
            print(
                f"Network error when connecting to {url}: {exc.reason}. "
                "Please check that JIRA_BASE_URL is reachable.",
                file=sys.stderr,
            )
            sys.exit(1)

        issues = data.get("issues", [])
        bugs.extend(issues)

        if start_at + max_results >= data.get("total", 0):
            break
        start_at += max_results

    return bugs


def print_bugs(bugs: list[dict]) -> None:
    """Print bugs in a human-readable table format."""
    if not bugs:
        print("No open bugs found in JIRA project CXREC.")
        return

    print(f"Found {len(bugs)} open bug(s) in JIRA project CXREC:\n")
    print(f"{'Key':<14} {'Priority':<12} {'Status':<20} {'Assignee':<24} {'Summary'}")
    print("-" * 100)

    for issue in bugs:
        key = issue.get("key", "")
        fields = issue.get("fields", {})
        summary = fields.get("summary", "")
        status = fields.get("status", {}).get("name", "")
        priority_obj = fields.get("priority") or {}
        priority = priority_obj.get("name", "None")
        assignee_obj = fields.get("assignee") or {}
        assignee = assignee_obj.get("displayName", "Unassigned")

        # Truncate long fields for display
        summary = summary[:60] + "..." if len(summary) > 63 else summary
        assignee = assignee[:22] + ".." if len(assignee) > 24 else assignee

        print(f"{key:<14} {priority:<12} {status:<20} {assignee:<24} {summary}")


def main() -> None:
    base_url = os.environ.get("JIRA_BASE_URL", "").strip()
    user = os.environ.get("JIRA_USER", "").strip()
    api_token = os.environ.get("JIRA_API_TOKEN", "").strip()

    missing = [
        name
        for name, val in [
            ("JIRA_BASE_URL", base_url),
            ("JIRA_USER", user),
            ("JIRA_API_TOKEN", api_token),
        ]
        if not val
    ]
    if missing:
        print(
            f"Error: Missing required environment variable(s): {', '.join(missing)}",
            file=sys.stderr,
        )
        sys.exit(1)

    bugs = get_open_bugs(base_url, user, api_token)
    print_bugs(bugs)


if __name__ == "__main__":
    main()
