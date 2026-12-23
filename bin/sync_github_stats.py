#!/usr/bin/env python3
"""Refresh GitHub & PyPI metrics in _data/repositories.yml.

Only live metrics owned by GitHub and PyPI are updated. Hand-written fields
(name, repo, role, description, website, paper, pypi, and non-empty language)
are preserved. If GitHub GraphQL is unavailable (e.g. no token), existing
GraphQL-derived stats in _data/repositories.yml are kept untouched.

Activity counts cover public repositories only. GitHub's own contribution
calendar mixes in anonymous private counts, so its totals and shading are not
used; daily counts are rebuilt from the individual public contributions.
"""

import datetime
import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

PATH = Path(__file__).resolve().parent.parent / "_data" / "repositories.yml"
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
USER_AGENT = "tylerbarna.com stats sync"

ATTEMPTS = 3
FIRST_YEAR = 2020
# GitHub files activity under the local date; UTC would push evenings to the next day.
TIMEZONE = ZoneInfo("America/Chicago")

# One month of activity. Commit contributions come as one node per repository
# per day, so a month always fits in a single page of 100.
ACTIVITY_FRAGMENT = """
fragment activity on ContributionsCollection {
  commitContributionsByRepository(maxRepositories: 100) {
    repository { nameWithOwner isPrivate }
    contributions(first: 100) {
      pageInfo { hasNextPage }
      nodes { occurredAt commitCount }
    }
  }
  issueContributions(first: 100) {
    pageInfo { hasNextPage }
    nodes { occurredAt issue { repository { isPrivate } } }
  }
  pullRequestContributions(first: 100) {
    pageInfo { hasNextPage }
    nodes { occurredAt pullRequest { repository { isPrivate } } }
  }
  pullRequestReviewContributions(first: 100) {
    pageInfo { hasNextPage }
    nodes { occurredAt pullRequestReview { repository { isPrivate } pullRequest { id } } }
  }
  repositoryContributions(first: 100) {
    pageInfo { hasNextPage }
    nodes { occurredAt repository { isPrivate } }
  }
}"""


def fetch_json(url: str, *, headers: dict | None = None, payload: dict | None = None):
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        req_headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=req_headers)
    for attempt in range(ATTEMPTS):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"  {url}: {exc}", file=sys.stderr)
            # A 4xx won't fix itself, except 429 (rate limited).
            if isinstance(exc, urllib.error.HTTPError) and exc.code < 500 and exc.code != 429:
                return None
        if attempt < ATTEMPTS - 1:
            time.sleep(5 * (attempt + 1))
    return None


def github_headers() -> dict:
    headers = {"Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    return headers


def run_graphql(query: str) -> dict | None:
    res = fetch_json("https://api.github.com/graphql", headers=github_headers(), payload={"query": query})
    if not res or "errors" in res or not res.get("data"):
        if res and "errors" in res:
            print(f"  GraphQL errors: {res['errors']}", file=sys.stderr)
        return None
    return res["data"]


def fetch_summary(username: str, repos: list[str]) -> dict | None:
    """Merged-PR counts, plus the dates GitHub's 53-week calendar covers."""
    pr_aliases = "\n".join(
        f'  pr_{i}: search(query: "author:{username} type:pr is:merged is:public repo:{repo}", type: ISSUE, first: 1) {{ issueCount }}'
        for i, repo in enumerate(repos)
    )
    return run_graphql(f"""{{
  allMerged: search(query: "author:{username} type:pr is:merged is:public", type: ISSUE, first: 1) {{ issueCount }}
{pr_aliases}
  user(login: "{username}") {{
    contributionsCollection {{
      contributionCalendar {{ weeks {{ contributionDays {{ date }} }} }}
    }}
  }}
}}""")


def local_date(timestamp: str) -> str:
    moment = datetime.datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    return moment.astimezone(TIMEZONE).date().isoformat()


def fetch_public_activity(username: str) -> tuple[Counter, Counter, Counter] | None:
    """Count public contributions per day since FIRST_YEAR.

    Returns (all contributions by date, reviews by date, commits by (repo, date)),
    or None if any part is missing, so that partial counts are never published.
    """
    today = datetime.datetime.now(TIMEZONE).date()
    one_day = datetime.timedelta(days=1)
    daily, reviews, commits = Counter(), Counter(), Counter()
    reviewed_prs = set()

    for year in range(FIRST_YEAR, today.year + 1):
        # Ask for a day either side of each month, then keep only the month's own
        # days, so nothing near midnight on a month boundary is lost or repeated.
        aliases = []
        for m in range(1, (today.month if year == today.year else 12) + 1):
            start = datetime.date(year, m, 1) - one_day
            end = datetime.date(year + m // 12, m % 12 + 1, 1)
            aliases.append(
                f'    m{m:02}: contributionsCollection(from: "{start}T00:00:00Z", to: "{end}T23:59:59Z") {{ ...activity }}'
            )
        fields = "\n".join(aliases)
        data = run_graphql(f'{{\n  user(login: "{username}") {{\n{fields}\n  }}\n}}{ACTIVITY_FRAGMENT}')
        if not data or not data.get("user"):
            return None

        for alias, month in data["user"].items():
            prefix = f"{year}-{alias[1:]}-"
            by_repo = month["commitContributionsByRepository"]
            others = {
                "issue": month["issueContributions"],
                "pullRequest": month["pullRequestContributions"],
                "pullRequestReview": month["pullRequestReviewContributions"],
                "repository": month["repositoryContributions"],
            }
            pages = [r["contributions"] for r in by_repo] + list(others.values())
            if len(by_repo) >= 100 or any(page["pageInfo"]["hasNextPage"] for page in pages):
                print(f"  Too much activity in one month of {year}; keeping old counts.", file=sys.stderr)
                return None

            for item in by_repo:
                if item["repository"]["isPrivate"]:
                    continue
                repo = item["repository"]["nameWithOwner"].lower()
                for node in item["contributions"]["nodes"]:
                    day = local_date(node["occurredAt"])
                    if not day.startswith(prefix):
                        continue
                    daily[day] += node["commitCount"]
                    commits[repo, day] += node["commitCount"]

            for kind, page in others.items():
                for node in page["nodes"]:
                    subject = node[kind]
                    repo = subject if kind == "repository" else subject["repository"]
                    if repo["isPrivate"]:
                        continue
                    day = local_date(node["occurredAt"])
                    if not day.startswith(prefix):
                        continue
                    if kind == "pullRequestReview":
                        # Like GitHub, count a pull request once however often it was reviewed.
                        pr_id = subject["pullRequest"]["id"]
                        if pr_id in reviewed_prs:
                            continue
                        reviewed_prs.add(pr_id)
                        reviews[day] += 1
                    daily[day] += 1

    return daily, reviews, commits


def heatmap_levels(counts: list[int]) -> list[int]:
    """Shade each day 0-4: 0 for no activity, else its quartile among active days."""
    active = [c for c in counts if c]
    cutoffs = statistics.quantiles(active, n=4) if len(active) > 1 else []
    return [1 + sum(c > q for q in cutoffs) if c else 0 for c in counts]


def main() -> int:
    text = PATH.read_text(encoding="utf-8")
    header = "".join(line for line in text.splitlines(keepends=True) if line.startswith("#"))
    data = yaml.safe_load(text) or {}

    profile = data.setdefault("profile", {})
    username = profile.get("username", "tylerbarna")
    projects = data.get("projects", [])

    # 1. Per-project REST metadata + PyPI downloads
    for project in projects:
        repo = project["repo"]
        info = fetch_json(f"https://api.github.com/repos/{repo}", headers=github_headers())
        if info:
            project["stars"] = info["stargazers_count"]
            project["forks"] = info["forks_count"]
            # GitHub's language detection can be misleading (NMMA is reported as
            # "Jupyter Notebook"), so only fill the language in when it's missing.
            project.setdefault("language", info.get("language"))
            project["updated"] = info["pushed_at"][:10]
            print(f"  {repo}: {project['stars']} stars, {project['forks']} forks")

        pypi_pkg = project.get("pypi")
        if pypi_pkg:
            pypi_info = fetch_json(f"https://pypistats.org/api/packages/{pypi_pkg}/recent")
            if pypi_info and isinstance(pypi_info.get("data"), dict) and "last_month" in pypi_info["data"]:
                project["pypi_downloads_30d"] = int(pypi_info["data"]["last_month"])
                print(f"  pypi/{pypi_pkg}: {project['pypi_downloads_30d']} downloads/30d")

    # 2. Profile REST metadata
    user_info = fetch_json(f"https://api.github.com/users/{username}", headers=github_headers())
    if user_info and "public_repos" in user_info:
        profile["public_repos"] = int(user_info["public_repos"])

    # 3. Merged PRs and public activity
    repos = [p["repo"] for p in projects]
    if not TOKEN:
        print("  No GITHUB_TOKEN/GH_TOKEN set; skipping GraphQL activity sync.", file=sys.stderr)
    summary = fetch_summary(username, repos) if TOKEN else None
    activity = fetch_public_activity(username) if summary else None

    if summary:
        profile["merged_prs"] = int(summary["allMerged"]["issueCount"])
        for i, project in enumerate(projects):
            merged_n = int(summary[f"pr_{i}"]["issueCount"])
            if merged_n > 0:
                project["merged_prs"] = merged_n
            else:
                project.pop("merged_prs", None)

    if summary and activity:
        daily, reviews, commits = activity
        weeks = [
            [d["date"] for d in w["contributionDays"]]
            for w in summary["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        ]
        days = [day for week in weeks for day in week]

        profile["contributions_12m"] = sum(daily[d] for d in days)
        profile["reviews_12m"] = sum(reviews[d] for d in days)

        by_year = Counter()
        for day, n in daily.items():
            by_year[int(day[:4])] += n
        if by_year:
            last_year = datetime.datetime.now(TIMEZONE).year
            profile["contributions_by_year"] = {y: by_year[y] for y in range(min(by_year), last_year + 1)}

        level = dict(zip(days, heatmap_levels([daily[d] for d in days])))
        profile["calendar"] = {
            "start": days[0],
            "levels": ";".join("".join(str(level[d]) for d in week) for week in weeks),
            "counts": ";".join(",".join(str(daily[d]) for d in week) for week in weeks),
        }

        for project in projects:
            commits_n = sum(commits[project["repo"].lower(), d] for d in days)
            if commits_n > 0:
                project["commits_12m"] = commits_n
            else:
                project.pop("commits_12m", None)

        print(
            f"  profile/{username}: {profile['merged_prs']} merged PRs, "
            f"{profile['contributions_12m']} public contributions (12m)"
        )
    else:
        # Shown on the workflow run's page, so stale numbers don't go unnoticed.
        print("::warning::GitHub activity was not updated; the software page keeps its previous counts.")

    new = header + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=1000)
    if new != text:
        PATH.write_text(new, encoding="utf-8")
        print(f"Updated {PATH.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
