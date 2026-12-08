#!/usr/bin/env python3
"""Refresh GitHub & PyPI metrics in _data/repositories.yml.

Only live metrics owned by GitHub and PyPI are updated. Hand-written fields
(name, repo, role, description, website, paper, pypi, and non-empty language)
are preserved. If GitHub GraphQL is unavailable (e.g. no token), existing
GraphQL-derived stats in _data/repositories.yml are kept untouched.
"""

import datetime
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

import yaml

PATH = Path(__file__).resolve().parent.parent / "_data" / "repositories.yml"
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
USER_AGENT = "tylerbarna.com stats sync"

LEVEL_MAP = {
    "NONE": "0",
    "FIRST_QUARTILE": "1",
    "SECOND_QUARTILE": "2",
    "THIRD_QUARTILE": "3",
    "FOURTH_QUARTILE": "4",
}


def fetch_json(url: str, *, headers: dict | None = None, payload: dict | None = None):
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        req_headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=req_headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"  {url}: {exc}", file=sys.stderr)
        return None


def github_headers() -> dict:
    headers = {"Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    return headers


def fetch_graphql(username: str, repos: list[str]) -> dict | None:
    if not TOKEN:
        print("  No GITHUB_TOKEN/GH_TOKEN set; skipping GraphQL activity sync.", file=sys.stderr)
        return None

    current_year = datetime.datetime.now(datetime.timezone.utc).year
    years = list(range(2020, current_year + 1))

    pr_aliases = "\n".join(
        f'  pr_{i}: search(query: "author:{username} type:pr is:merged repo:{repo}", type: ISSUE, first: 1) {{ issueCount }}'
        for i, repo in enumerate(repos)
    )
    year_aliases = "\n".join(
        f'    y{y}: contributionsCollection(from: "{y}-01-01T00:00:00Z", to: "{y}-12-31T23:59:59Z") {{'
        f' contributionCalendar {{ totalContributions }} }}'
        for y in years
    )

    query = f"""{{
  allMerged: search(query: "author:{username} type:pr is:merged is:public", type: ISSUE, first: 1) {{ issueCount }}
{pr_aliases}
  user(login: "{username}") {{
    contributionsCollection {{
      totalPullRequestReviewContributions
      contributionCalendar {{
        totalContributions
        weeks {{
          contributionDays {{
            date
            contributionCount
            contributionLevel
          }}
        }}
      }}
      commitContributionsByRepository(maxRepositories: 50) {{
        repository {{ nameWithOwner }}
        contributions {{ totalCount }}
      }}
    }}
{year_aliases}
  }}
}}"""

    res = fetch_json("https://api.github.com/graphql", headers=github_headers(), payload={"query": query})
    if not res or "errors" in res or not res.get("data"):
        if res and "errors" in res:
            print(f"  GraphQL errors: {res['errors']}", file=sys.stderr)
        return None
    return res["data"]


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

    # 3. Single GraphQL activity & per-repo contribution sync
    gql = fetch_graphql(username, [p["repo"] for p in projects])
    if gql:
        user_data = gql.get("user") or {}
        cc = user_data.get("contributionsCollection") or {}
        cal = cc.get("contributionCalendar") or {}

        if gql.get("allMerged"):
            profile["merged_prs"] = int(gql["allMerged"]["issueCount"])
        if "totalContributions" in cal:
            profile["contributions_12m"] = int(cal["totalContributions"])
        if "totalPullRequestReviewContributions" in cc:
            profile["reviews_12m"] = int(cc["totalPullRequestReviewContributions"])

        current_year = datetime.datetime.now(datetime.timezone.utc).year
        by_year = {}
        started = False
        for y in range(2020, current_year + 1):
            y_data = user_data.get(f"y{y}")
            if not y_data:
                continue
            total = int(y_data["contributionCalendar"]["totalContributions"])
            if total > 0 or started:
                started = True
                by_year[y] = total
        if by_year:
            profile["contributions_by_year"] = by_year

        weeks = cal.get("weeks") or []
        if weeks and weeks[0].get("contributionDays"):
            start_date = weeks[0]["contributionDays"][0]["date"]
            levels_str = ";".join(
                "".join(LEVEL_MAP.get(d["contributionLevel"], "0") for d in w["contributionDays"])
                for w in weeks
            )
            counts_str = ";".join(
                ",".join(str(int(d["contributionCount"])) for d in w["contributionDays"])
                for w in weeks
            )
            profile["calendar"] = {
                "start": start_date,
                "levels": levels_str,
                "counts": counts_str,
            }

        commits_by_repo = {
            item["repository"]["nameWithOwner"].lower(): int(item["contributions"]["totalCount"])
            for item in cc.get("commitContributionsByRepository", [])
            if item.get("repository")
        }

        for i, project in enumerate(projects):
            pr_node = gql.get(f"pr_{i}")
            if pr_node is not None:
                merged_n = int(pr_node["issueCount"])
                if merged_n > 0:
                    project["merged_prs"] = merged_n
                else:
                    project.pop("merged_prs", None)

            commits_n = commits_by_repo.get(project["repo"].lower(), 0)
            if commits_n > 0:
                project["commits_12m"] = commits_n
            else:
                project.pop("commits_12m", None)

        print(
            f"  profile/{username}: {profile.get('merged_prs')} merged PRs, "
            f"{profile.get('contributions_12m')} contributions (12m)"
        )

    new = header + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=1000)
    if new != text:
        PATH.write_text(new, encoding="utf-8")
        print(f"Updated {PATH.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
