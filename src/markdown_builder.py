"""Builds the Markdown sections for the GitHub profile README."""

from __future__ import annotations

from datetime import datetime
import re
import urllib.parse

from src.github_client import PublicRepository, RepositorySummary


REPOS_START_MARKER = "<!-- REPOS:START -->"
REPOS_END_MARKER = "<!-- REPOS:END -->"
START_MARKER = "<!-- CONTRIBUTIONS:START -->"
END_MARKER = "<!-- CONTRIBUTIONS:END -->"
MAX_DESCRIPTION_LENGTH = 90


def format_date_iso(iso_date: str) -> str:
    """Formats an ISO UTC timestamp as YYYY-MM-DD."""
    if not iso_date:
        return "—"
    try:
        parsed = datetime.fromisoformat(iso_date.replace("Z", "+00:00"))
        return parsed.strftime("%Y-%m-%d")
    except ValueError:
        return iso_date[:10]


def escape_markdown_text(text: str) -> str:
    """Collapses whitespace and escapes characters that could break Markdown tables."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    cleaned = cleaned.replace("|", "\\|")
    cleaned = cleaned.replace("<", "&lt;").replace(">", "&gt;")
    return cleaned


def truncate_text(text: str, max_length: int = MAX_DESCRIPTION_LENGTH) -> str:
    """Shortens long text at a word boundary for clean table rendering."""
    if len(text) <= max_length:
        return text
    truncated = text[: max_length - 1]
    if " " in truncated:
        truncated = truncated.rsplit(" ", maxsplit=1)[0]
    return truncated.rstrip(" ,;:-") + "…"


def _build_repo_prs_url(repo_full_name: str, username: str) -> str:
    """Builds a filtered URL showing the user's merged PRs in a repository."""
    query = urllib.parse.urlencode(
        {"q": f"is:pr author:{username} is:merged"}
    )
    return f"https://github.com/{repo_full_name}/pulls?{query}"


def build_repositories_section(repos: list[PublicRepository]) -> str:
    """Generates the Markdown table of owned public repositories."""
    if not repos:
        return "_No public repositories found yet._"

    total_repos = len(repos)
    repo_label = "public repository" if total_repos == 1 else "public repositories"

    lines = [
        f"Total: **{total_repos} {repo_label}** (sorted by last update, excluding forks).",
        "",
        "| Repository | Description | Language | Stars | Last updated |",
        "| :--- | :--- | :---: | :---: | :---: |",
    ]

    for repo in repos:
        description = (
            escape_markdown_text(truncate_text(repo.description))
            if repo.description
            else "—"
        )
        language = escape_markdown_text(repo.language) if repo.language else "—"
        updated_date = format_date_iso(repo.updated_at)
        lines.append(
            f"| [{repo.name}]({repo.url}) | {description} | {language} | {repo.stars} | {updated_date} |"
        )

    return "\n".join(lines)


def build_contributions_section(
    repos: list[RepositorySummary],
    username: str,
) -> str:
    """Generates the Markdown block with summary, table, and expandable PR list."""
    if not repos:
        return (
            "_No public merged Pull Requests in external repositories "
            "were found yet._"
        )

    total_prs = sum(len(repo.prs) for repo in repos)
    total_repos = len(repos)
    pr_label = "merged PR" if total_prs == 1 else "merged PRs"
    repo_label = "public repository" if total_repos == 1 else "public repositories"

    lines = [
        f"Total: **{total_prs} {pr_label}** across **{total_repos} {repo_label}**.",
        "",
        "| Repository | Description | Merged PRs | Last contribution |",
        "| :--- | :--- | :---: | :---: |",
    ]

    for repo in repos:
        description = (
            escape_markdown_text(truncate_text(repo.description))
            if repo.description
            else "—"
        )
        prs_url = _build_repo_prs_url(repo.full_name, username)
        pr_count_link = f"[{len(repo.prs)}]({prs_url})"
        latest_date = format_date_iso(repo.latest_merged_at)
        lines.append(
            f"| [{repo.full_name}]({repo.url}) | {description} | {pr_count_link} | {latest_date} |"
        )

    lines.extend(
        [
            "",
            "<details>",
            f"<summary>View all merged PRs ({total_prs})</summary>",
            "",
        ]
    )

    for repo in repos:
        lines.append(f"#### [{repo.full_name}]({repo.url})")
        for pr in repo.prs:
            title = escape_markdown_text(pr.title)
            merged_date = format_date_iso(pr.merged_at)
            lines.append(f"- [#{pr.number}]({pr.url}) — {title} ({merged_date})")
        lines.append("")

    lines.append("</details>")
    return "\n".join(lines).rstrip()


def replace_marked_section(
    readme_content: str,
    start_marker: str,
    end_marker: str,
    section_markdown: str,
) -> str:
    """Replaces the content between the given HTML comment markers."""
    if start_marker not in readme_content or end_marker not in readme_content:
        raise ValueError(
            f"README must contain '{start_marker}' and '{end_marker}' markers."
        )

    pattern = re.compile(
        rf"({re.escape(start_marker)})(.*?)({re.escape(end_marker)})",
        flags=re.DOTALL,
    )
    replacement = f"\\1\n{section_markdown}\n\\3"
    updated, count = pattern.subn(replacement, readme_content, count=1)
    if count != 1:
        raise ValueError(f"Could not update section between {start_marker} and {end_marker}.")
    return updated


def replace_contributions_section(readme_content: str, section_markdown: str) -> str:
    """Replaces the content between CONTRIBUTIONS:START and END markers."""
    return replace_marked_section(readme_content, START_MARKER, END_MARKER, section_markdown)
