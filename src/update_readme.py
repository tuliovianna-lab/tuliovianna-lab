"""Updates the profile README with owned public repositories and merged PRs."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

# Allows running both `python src/update_readme.py` and `python -m src.update_readme`.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.github_client import (  # noqa: E402
    fetch_merged_prs,
    fetch_public_repositories,
    group_by_repository,
)
from src.markdown_builder import (  # noqa: E402
    END_MARKER,
    REPOS_END_MARKER,
    REPOS_START_MARKER,
    START_MARKER,
    build_contributions_section,
    build_repositories_section,
    replace_marked_section,
)


DEFAULT_USERNAME = "tuliovianna-lab"
DEFAULT_README_PATH = PROJECT_ROOT / "README.md"


def parse_args() -> argparse.Namespace:
    """Parses optional command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Updates the public repositories and merged PRs sections in README.md."
    )
    parser.add_argument(
        "--username",
        default=os.environ.get("GITHUB_USERNAME", DEFAULT_USERNAME),
        help=f"GitHub username (default: {DEFAULT_USERNAME}).",
    )
    parser.add_argument(
        "--readme",
        type=Path,
        default=DEFAULT_README_PATH,
        help="Path to the README.md file to update.",
    )
    parser.add_argument(
        "--include-forks",
        action="store_true",
        help="Include forked repositories in the public repositories table.",
    )
    parser.add_argument(
        "--include-profile-repo",
        action="store_true",
        help="Include the special profile repository (<user>/<user>) in the table.",
    )
    parser.add_argument(
        "--include-own",
        action="store_true",
        help="Include merged PRs in the user's own repositories.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the generated sections without modifying README.md.",
    )
    return parser.parse_args()


def main() -> int:
    """Fetches GitHub data and updates README.md sections if changed."""
    args = parse_args()
    token = os.environ.get("GITHUB_TOKEN") or None

    print(f"Fetching public repositories for '{args.username}'...")
    public_repos = fetch_public_repositories(
        username=args.username,
        token=token,
        include_forks=args.include_forks,
        include_profile_repo=args.include_profile_repo,
    )
    repos_section = build_repositories_section(public_repos)

    print(f"Fetching public merged PRs for '{args.username}'...")
    prs = fetch_merged_prs(
        username=args.username,
        token=token,
        include_own_repos=args.include_own,
    )
    contribution_repos = group_by_repository(prs, token=token)
    contributions_section = build_contributions_section(
        contribution_repos,
        username=args.username,
    )

    if args.dry_run:
        print("\n--- PUBLIC REPOSITORIES PREVIEW ---\n")
        print(repos_section)
        print("\n--- CONTRIBUTIONS PREVIEW ---\n")
        print(contributions_section)
        return 0

    original = args.readme.read_text(encoding="utf-8")
    updated = replace_marked_section(
        original,
        REPOS_START_MARKER,
        REPOS_END_MARKER,
        repos_section,
    )
    updated = replace_marked_section(
        updated,
        START_MARKER,
        END_MARKER,
        contributions_section,
    )

    if updated == original:
        print("No changes detected. README.md is already up to date.")
        return 0

    args.readme.write_text(updated, encoding="utf-8", newline="\n")
    print(
        f"Updated README.md with {len(public_repos)} public repositories and "
        f"{len(prs)} merged PRs across {len(contribution_repos)} external repositories."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
