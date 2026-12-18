# How this profile repository works

This is the special `tuliovianna-lab/tuliovianna-lab` repository. Because its name matches the username, GitHub automatically renders [`README.md`](../README.md) at the top of the profile page — **without hiding** the bio, pinned repositories, contribution graph, or activity feed.

> Technical documentation lives here in `docs/` to keep the root `README.md` clean as the profile showcase.

## Project structure

```text
tuliovianna-lab/
├── .github/
│   └── workflows/
│       ├── update-contributions.yml  # Daily automation for the merged PRs table
│       └── update-metrics.yml        # Daily automation for assets/metrics.svg
├── assets/
│   └── metrics.svg                   # Generated compact lowlighter/metrics SVG
├── docs/
│   └── HOW_IT_WORKS.md               # This guide
├── src/
│   ├── __init__.py                   # Marks src as a Python package
│   ├── github_client.py              # Queries the public GitHub REST API
│   ├── markdown_builder.py           # Builds the Markdown table and expandable list
│   └── update_readme.py              # Main entry point that updates README.md
├── .gitignore                        # Ignores caches and local files
└── README.md                         # Profile homepage content
```

## What each module does

- **`src/github_client.py`**: queries the public GitHub API for:
  - Owned public repositories (`type=owner`), excluding forks and the profile repository `<user>/<user>` by default, sorted by last push date (`pushed_at`);
  - Public merged Pull Requests authored by `tuliovianna-lab` in **external** repositories (`-user:tuliovianna-lab`), along with each repository's short description.

  It uses only the Python standard library — no external packages required.

- **`src/markdown_builder.py`**: formats the data into:
  1. A **Public Repositories** table (name, description, language, stars, and last update date);
  2. An **Open Source Contributions** summary line and table (one row per repository, description, linked count, and last contribution date);
  3. A collapsible `<details>` section listing every merged PR with its number, title, link, and merge date.

- **`src/update_readme.py`**: reads `README.md`, replaces only the content between `<!-- REPOS:START -->` / `<!-- REPOS:END -->` and `<!-- CONTRIBUTIONS:START -->` / `<!-- CONTRIBUTIONS:END -->`, and writes the file **only when there is an actual change**.

- **`.github/workflows/update-contributions.yml`**: runs `src/update_readme.py` every day at `06:00 UTC` (`03:00 BRT`). It can also be triggered manually via **Actions** → **Update profile contributions** → **Run workflow**.

- **`.github/workflows/update-metrics.yml`**: uses [`lowlighter/metrics`](https://github.com/lowlighter/metrics) with a compact configuration (`base: header, repositories`, `plugin_languages`, and `plugin_isocalendar` set to `half-year`) to generate `assets/metrics.svg` directly inside this repository. It reads public profile data using the read-only `METRICS_TOKEN` repository secret (so all public repositories and languages are included) and commits updates with the built-in `GITHUB_TOKEN`. It runs daily at `06:00 UTC` (`03:00 BRT`) and only commits when data changes (`output_condition: data-changed`).

## Running locally (optional)

```powershell
# Preview the generated section without modifying README.md
python src/update_readme.py --dry-run

# Update README.md in place
python src/update_readme.py
```

Optional flags:
- `--username YOUR_USERNAME`: query another public GitHub user.
- `--include-forks`: include forked repositories in the public repositories table.
- `--include-profile-repo`: include the `<user>/<user>` profile repository in the table.
- `--include-own`: include merged PRs in your own repositories.
- `--readme path/to/file.md`: target a different Markdown file.

## Disabling or reverting

- To pause automatic updates: disable the workflow under the **Actions** tab.
- To remove the profile README banner: delete/empty `README.md`, make the repository private, or delete the repository. The rest of the profile immediately returns to its default layout.
