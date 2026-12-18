"""Lightweight client for the public GitHub REST API (zero external dependencies)."""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any
import urllib.error
import urllib.parse
import urllib.request


API_BASE_URL = "https://api.github.com"
USER_AGENT = "tuliovianna-lab-profile-updater"
MAX_SEARCH_PAGES = 10  # GitHub Search API cap (10 * 100 = 1000 results).
MAX_REPOS_PAGES = 10


@dataclass(frozen=True)
class PublicRepository:
    """Represents a public repository owned by the user."""

    name: str
    full_name: str
    url: str
    description: str
    language: str
    stars: int
    updated_at: str


@dataclass(frozen=True)
class PullRequest:
    """Represents a merged Pull Request in a public repository."""

    repo_full_name: str
    number: int
    title: str
    url: str
    merged_at: str


@dataclass(frozen=True)
class RepositorySummary:
    """Groups merged Pull Requests belonging to the same repository."""

    full_name: str
    url: str
    description: str
    prs: list[PullRequest]

    @property
    def latest_merged_at(self) -> str:
        """Returns the ISO timestamp of the most recently merged PR in this repo."""
        return max((pr.merged_at for pr in self.prs), default="")


def _request_json(url: str, token: str | None = None) -> Any:
    """Performs a GET request against the GitHub API and returns decoded JSON."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"HTTP {exc.code} error while requesting {url}: {body[:300]}"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error while requesting {url}: {exc.reason}") from exc


def _extract_repo_full_name(repository_url: str) -> str:
    """Extracts 'owner/repo' from a GitHub API URL (e.g. .../repos/owner/repo)."""
    marker = "/repos/"
    if marker not in repository_url:
        raise ValueError(f"Unexpected repository URL: {repository_url}")
    return repository_url.split(marker, maxsplit=1)[1].strip("/")


def fetch_public_repositories(
    username: str,
    token: str | None = None,
    include_forks: bool = False,
    include_profile_repo: bool = False,
) -> list[PublicRepository]:
    """Fetches public repositories owned by the user, sorted by last push date."""
    repos: list[PublicRepository] = []

    for page in range(1, MAX_REPOS_PAGES + 1):
        params = urllib.parse.urlencode(
            {
                "type": "owner",
                "sort": "pushed",
                "direction": "desc",
                "per_page": 100,
                "page": page,
            }
        )
        items = _request_json(
            f"{API_BASE_URL}/users/{urllib.parse.quote(username)}/repos?{params}",
            token=token,
        )
        if not items:
            break

        for item in items:
            if item.get("private", False):
                continue
            if not include_forks and item.get("fork", False):
                continue
            name = str(item["name"])
            if not include_profile_repo and name.lower() == username.lower():
                continue

            repos.append(
                PublicRepository(
                    name=name,
                    full_name=str(item["full_name"]),
                    url=str(item["html_url"]),
                    description=str(item.get("description") or "").strip(),
                    language=str(item.get("language") or "").strip(),
                    stars=int(item.get("stargazers_count", 0)),
                    updated_at=str(item.get("pushed_at") or item.get("updated_at") or ""),
                )
            )

        if len(items) < 100:
            break

    repos.sort(key=lambda repo: (repo.updated_at, repo.name.lower()), reverse=True)
    return repos


def fetch_merged_prs(
    username: str,
    token: str | None = None,
    include_own_repos: bool = False,
) -> list[PullRequest]:
    """Fetches all public merged PRs authored by the given user."""
    query_parts = [
        "type:pr",
        f"author:{username}",
        "is:merged",
        "is:public",
    ]
    if not include_own_repos:
        query_parts.append(f"-user:{username}")

    query = " ".join(query_parts)
    prs: list[PullRequest] = []

    for page in range(1, MAX_SEARCH_PAGES + 1):
        params = urllib.parse.urlencode(
            {
                "q": query,
                "sort": "updated",
                "order": "desc",
                "per_page": 100,
                "page": page,
            }
        )
        data = _request_json(f"{API_BASE_URL}/search/issues?{params}", token=token)
        items = data.get("items", [])

        for item in items:
            merged_at = (
                item.get("pull_request", {}).get("merged_at")
                or item.get("closed_at")
                or ""
            )
            prs.append(
                PullRequest(
                    repo_full_name=_extract_repo_full_name(item["repository_url"]),
                    number=int(item["number"]),
                    title=str(item.get("title", "")).strip(),
                    url=str(item["html_url"]),
                    merged_at=str(merged_at),
                )
            )

        total_count = int(data.get("total_count", 0))
        if not items or len(prs) >= total_count:
            break

    return prs


def fetch_repo_description(repo_full_name: str, token: str | None = None) -> str:
    """Fetches a repository's public description (returns empty string if unavailable)."""
    url = f"{API_BASE_URL}/repos/{repo_full_name}"
    try:
        data = _request_json(url, token=token)
    except RuntimeError:
        return ""
    description = data.get("description")
    return str(description).strip() if description else ""


def group_by_repository(
    prs: list[PullRequest],
    token: str | None = None,
) -> list[RepositorySummary]:
    """Groups PRs by repository and sorts by count and recency."""
    grouped: dict[str, list[PullRequest]] = {}
    for pr in prs:
        grouped.setdefault(pr.repo_full_name, []).append(pr)

    summaries: list[RepositorySummary] = []
    for full_name, repo_prs in grouped.items():
        sorted_prs = sorted(
            repo_prs,
            key=lambda pr: (pr.merged_at, pr.number),
            reverse=True,
        )
        summaries.append(
            RepositorySummary(
                full_name=full_name,
                url=f"https://github.com/{full_name}",
                description=fetch_repo_description(full_name, token=token),
                prs=sorted_prs,
            )
        )

    summaries.sort(
        key=lambda repo: (len(repo.prs), repo.latest_merged_at, repo.full_name.lower()),
        reverse=True,
    )
    return summaries
