"""Cliente leve para a API REST pública do GitHub (sem dependências externas)."""

from __future__ import annotations

from dataclasses import dataclass
import json
import urllib.error
import urllib.parse
import urllib.request


API_BASE_URL = "https://api.github.com"
USER_AGENT = "tuliovianna-lab-profile-updater"
MAX_SEARCH_PAGES = 10  # Limite da Search API do GitHub (10 * 100 = 1000 itens).


@dataclass(frozen=True)
class PullRequest:
    """Representa uma Pull Request mesclada em um repositório público."""

    repo_full_name: str
    number: int
    title: str
    url: str
    merged_at: str


@dataclass(frozen=True)
class RepositorySummary:
    """Agrupa as Pull Requests mescladas de um mesmo repositório."""

    full_name: str
    url: str
    description: str
    prs: list[PullRequest]

    @property
    def latest_merged_at(self) -> str:
        """Retorna a data ISO da PR mais recentemente mesclada neste repositório."""
        return max((pr.merged_at for pr in self.prs), default="")


def _request_json(url: str, token: str | None = None) -> dict:
    """Faz uma requisição GET na API do GitHub e devolve o JSON decodificado."""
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
            f"Erro HTTP {exc.code} ao consultar {url}: {body[:300]}"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Falha de rede ao consultar {url}: {exc.reason}") from exc


def _extract_repo_full_name(repository_url: str) -> str:
    """Extrai 'dono/repo' a partir da URL da API (ex.: .../repos/dono/repo)."""
    marker = "/repos/"
    if marker not in repository_url:
        raise ValueError(f"URL de repositório inesperada: {repository_url}")
    return repository_url.split(marker, maxsplit=1)[1].strip("/")


def fetch_merged_prs(
    username: str,
    token: str | None = None,
    include_own_repos: bool = False,
) -> list[PullRequest]:
    """Busca todas as PRs públicas mescladas criadas pelo usuário informado."""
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
    """Busca a descrição pública de um repositório (retorna vazio se indisponível)."""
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
    """Agrupa as PRs por repositório e ordena por volume e recência."""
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
