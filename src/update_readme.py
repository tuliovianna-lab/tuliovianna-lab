"""Updates the profile README with repositories containing merged Pull Requests."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

# Allows running both `python src/update_readme.py` and `python -m src.update_readme`.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.github_client import fetch_merged_prs, group_by_repository  # noqa: E402
from src.markdown_builder import (  # noqa: E402
    build_contributions_section,
    replace_contributions_section,
)


DEFAULT_USERNAME = "tuliovianna-lab"
DEFAULT_README_PATH = PROJECT_ROOT / "README.md"


def parse_args() -> argparse.Namespace:
    """Parses optional command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Updates the list of repositories with merged PRs in README.md."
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
        "--include-own",
        action="store_true",
        help="Include merged PRs in the user's own repositories.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the generated section without modifying README.md.",
    )
    return parser.parse_args()


def main() -> int:
    """Fetches merged PRs from the GitHub API and updates README.md if changed."""
    args = parse_args()
    token = os.environ.get("GITHUB_TOKEN") or None

    print(f"Fetching public merged PRs for '{args.username}'...")
    prs = fetch_merged_prs(
        username=args.username,
        token=token,
        include_own_repos=args.include_own,
    )
    repos = group_by_repository(prs, token=token)
    section = build_contributions_section(repos, username=args.username)

    if args.dry_run:
        print("\n--- GENERATED SECTION PREVIEW ---\n")
        print(section)
        return 0

    original = args.readme.read_text(encoding="utf-8")
    updated = replace_contributions_section(original, section)

    if updated == original:
        print("No changes detected. README.md is already up to date.")
        return 0

    args.readme.write_text(updated, encoding="utf-8", newline="\n")
    print(
        f"Updated README.md with {len(prs)} merged PRs "
        f"across {len(repos)} repositories."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
