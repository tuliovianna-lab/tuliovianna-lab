"""Montagem da seção Markdown de contribuições para o README do perfil."""

from __future__ import annotations

from datetime import datetime
import re
import urllib.parse

from src.github_client import RepositorySummary


START_MARKER = "<!-- CONTRIBUTIONS:START -->"
END_MARKER = "<!-- CONTRIBUTIONS:END -->"
MAX_DESCRIPTION_LENGTH = 90


def format_date_br(iso_date: str) -> str:
    """Converte uma data ISO (UTC) para o formato brasileiro DD/MM/AAAA."""
    if not iso_date:
        return "—"
    try:
        parsed = datetime.fromisoformat(iso_date.replace("Z", "+00:00"))
        return parsed.strftime("%d/%m/%Y")
    except ValueError:
        return iso_date[:10]


def escape_markdown_text(text: str) -> str:
    """Remove quebras de linha e escapa caracteres que podem quebrar tabelas Markdown."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    cleaned = cleaned.replace("|", "\\|")
    cleaned = cleaned.replace("<", "&lt;").replace(">", "&gt;")
    return cleaned


def truncate_text(text: str, max_length: int = MAX_DESCRIPTION_LENGTH) -> str:
    """Encurta textos longos no limite de palavra para leitura limpa na tabela."""
    if len(text) <= max_length:
        return text
    truncated = text[: max_length - 1]
    if " " in truncated:
        truncated = truncated.rsplit(" ", maxsplit=1)[0]
    return truncated.rstrip(" ,;:-") + "…"


def _build_repo_prs_url(repo_full_name: str, username: str) -> str:
    """Cria o link filtrado para todas as PRs mescladas do usuário no repositório."""
    query = urllib.parse.urlencode(
        {"q": f"is:pr author:{username} is:merged"}
    )
    return f"https://github.com/{repo_full_name}/pulls?{query}"


def build_contributions_section(
    repos: list[RepositorySummary],
    username: str,
) -> str:
    """Gera o bloco Markdown completo com resumo, tabela e lista expansível de PRs."""
    if not repos:
        return (
            "_Nenhuma Pull Request pública mesclada em repositórios de terceiros "
            "foi encontrada até o momento._"
        )

    total_prs = sum(len(repo.prs) for repo in repos)
    total_repos = len(repos)
    pr_label = "PR mesclada" if total_prs == 1 else "PRs mescladas"
    repo_label = "repositório público" if total_repos == 1 else "repositórios públicos"

    lines = [
        f"Total: **{total_prs} {pr_label}** em **{total_repos} {repo_label}**.",
        "",
        "| Repositório | Descrição | PRs mescladas | Última contribuição |",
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
        latest_date = format_date_br(repo.latest_merged_at)
        lines.append(
            f"| [{repo.full_name}]({repo.url}) | {description} | {pr_count_link} | {latest_date} |"
        )

    lines.extend(
        [
            "",
            "<details>",
            f"<summary>Ver todas as PRs mescladas ({total_prs})</summary>",
            "",
        ]
    )

    for repo in repos:
        lines.append(f"#### [{repo.full_name}]({repo.url})")
        for pr in repo.prs:
            title = escape_markdown_text(pr.title)
            merged_date = format_date_br(pr.merged_at)
            lines.append(f"- [#{pr.number}]({pr.url}) — {title} ({merged_date})")
        lines.append("")

    lines.append("</details>")
    return "\n".join(lines).rstrip()


def replace_contributions_section(readme_content: str, section_markdown: str) -> str:
    """Substitui o trecho entre os marcadores CONTRIBUTIONS:START e END no README."""
    if START_MARKER not in readme_content or END_MARKER not in readme_content:
        raise ValueError(
            f"O README precisa conter os marcadores '{START_MARKER}' e '{END_MARKER}'."
        )

    pattern = re.compile(
        rf"({re.escape(START_MARKER)})(.*?)({re.escape(END_MARKER)})",
        flags=re.DOTALL,
    )
    replacement = f"\\1\n{section_markdown}\n\\3"
    updated, count = pattern.subn(replacement, readme_content, count=1)
    if count != 1:
        raise ValueError("Não foi possível atualizar a seção de contribuições no README.")
    return updated
