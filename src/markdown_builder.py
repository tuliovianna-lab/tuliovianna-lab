"""Builds the Markdown contributions section for the profile README."""

from __future__ import annotations

from datetime import datetime
import re
import urllib.parse

from src.github_client import RepositorySummary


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


def replace_contributions_section(readme_content: str, section_markdown: str) -> str:
    """Replaces the content between CONTRIBUTIONS:START and END markers."""
    if START_MARKER not in readme_content or END_MARKER not in readme_content:
        raise ValueError(
            f"README must contain '{START_MARKER}' and '{END_MARKER}' markers."
        )

    pattern = re.compile(
        rf"({re.escape(START_MARKER)})(.*?)({re.escape(END_MARKER)})",
        flags=re.DOTALL,
    )
    replacement = f"\\1\n{section_markdown}\n\\3"
    updated, count = pattern.subn(replacement, readme_content, count=1)
    if count != 1:
        raise ValueError("Could not update the contributions section in README.")
    return updated
