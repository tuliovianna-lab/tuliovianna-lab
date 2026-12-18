"""Atualiza o README do perfil com os repositórios onde há PRs mescladas."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

# Permite executar tanto `python src/update_readme.py` quanto `python -m src.update_readme`.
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
    """Lê os argumentos opcionais da linha de comando."""
    parser = argparse.ArgumentParser(
        description="Atualiza a lista de repositórios com PRs mescladas no README."
    )
    parser.add_argument(
        "--username",
        default=os.environ.get("GITHUB_USERNAME", DEFAULT_USERNAME),
        help=f"Usuário do GitHub (padrão: {DEFAULT_USERNAME}).",
    )
    parser.add_argument(
        "--readme",
        type=Path,
        default=DEFAULT_README_PATH,
        help="Caminho do arquivo README.md a ser atualizado.",
    )
    parser.add_argument(
        "--include-own",
        action="store_true",
        help="Inclui PRs mescladas nos próprios repositórios do usuário.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Exibe o trecho gerado sem modificar o README.md.",
    )
    return parser.parse_args()


def main() -> int:
    """Executa a coleta na API do GitHub e atualiza o README se houver mudança."""
    args = parse_args()
    token = os.environ.get("GITHUB_TOKEN") or None

    print(f"Buscando PRs públicas mescladas de '{args.username}'...")
    prs = fetch_merged_prs(
        username=args.username,
        token=token,
        include_own_repos=args.include_own,
    )
    repos = group_by_repository(prs, token=token)
    section = build_contributions_section(repos, username=args.username)

    if args.dry_run:
        print("\n--- PRÉVIA DA SEÇÃO GERADA ---\n")
        print(section)
        return 0

    original = args.readme.read_text(encoding="utf-8")
    updated = replace_contributions_section(original, section)

    if updated == original:
        print("Nenhuma alteração detectada. O README.md já está atualizado.")
        return 0

    args.readme.write_text(updated, encoding="utf-8", newline="\n")
    print(
        f"README.md atualizado com {len(prs)} PRs mescladas "
        f"em {len(repos)} repositórios."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
