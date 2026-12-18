# Como este repositório de perfil funciona

Este é o repositório especial `tuliovianna-lab/tuliovianna-lab`. Por ter exatamente o mesmo nome do usuário, o GitHub exibe automaticamente o conteúdo do arquivo [`README.md`](../README.md) no topo da página inicial do perfil — **sem apagar** a bio, os repositórios fixados, o gráfico de contribuições ou o histórico de atividades.

> A documentação técnica fica aqui em `docs/` para manter o `README.md` da raiz limpo, funcionando apenas como vitrine do perfil.

## Estrutura de pastas e arquivos

```text
tuliovianna-lab/
├── .github/
│   └── workflows/
│       └── update-contributions.yml  # Automação diária no GitHub Actions
├── docs/
│   └── COMO_FUNCIONA.md              # Este guia didático
├── src/
│   ├── __init__.py                   # Marca a pasta como pacote Python
│   ├── github_client.py              # Consulta a API pública do GitHub
│   ├── markdown_builder.py           # Monta a tabela e a lista expansível em Markdown
│   └── update_readme.py              # Script principal que orquestra a atualização
├── .gitignore                        # Ignora caches e arquivos locais
└── README.md                         # Página exibida na capa do perfil
```

## O que cada módulo faz

- **`src/github_client.py`**: consulta a *API* (interface de comunicação entre programas) pública do GitHub procurando apenas *Pull Requests* (pedidos de alteração de código) que atendem a todos estes critérios:
  - Criadas pelo usuário `tuliovianna-lab`;
  - Públicas (`is:public`);
  - **Mescladas** (`is:merged`), isto é, aceitas e incorporadas ao projeto;
  - De repositórios de **terceiros** (`-user:tuliovianna-lab`).
  
  Também busca a descrição curta de cada repositório encontrado. Usa somente a biblioteca padrão do Python — não precisa instalar nenhum pacote extra.

- **`src/markdown_builder.py`**: transforma os dados em:
  1. Uma linha de resumo com o total de PRs mescladas e repositórios;
  2. Uma tabela limpa (uma linha por repositório, com descrição, contagem linkada e data da última contribuição);
  3. Uma seção expansível (`<details>`) listando cada PR com link direto, número, título e data.

- **`src/update_readme.py`**: lê o `README.md`, substitui apenas o trecho entre os marcadores `<!-- CONTRIBUTIONS:START -->` e `<!-- CONTRIBUTIONS:END -->` e salva o arquivo **somente se houver mudança real**.

- **`.github/workflows/update-contributions.yml`**: configura o *GitHub Actions* (automação gratuita executada nos servidores do GitHub) para rodar `src/update_readme.py` todos os dias às `06:00 UTC` (`03:00` no horário de Brasília). Também pode ser disparado manualmente pela aba **Actions** → **Atualizar contribuições do perfil** → **Run workflow**.

## Como executar localmente (opcional)

No terminal, dentro da pasta do projeto:

```powershell
# Apenas mostra a prévia sem alterar o README.md
python src/update_readme.py --dry-run

# Atualiza o README.md de fato
python src/update_readme.py
```

Parâmetros opcionais:
- `--username SEU_USUARIO`: consulta outro usuário público do GitHub.
- `--include-own`: inclui PRs mescladas nos seus próprios repositórios.
- `--readme caminho/do/arquivo.md`: aponta para outro arquivo Markdown.

## Como desativar ou reverter

- Para parar a atualização automática: desative o fluxo na aba **Actions** do repositório.
- Para remover a vitrine do topo do perfil: esvazie/apague o `README.md`, torne o repositório privado ou exclua o repositório. O restante do perfil volta instantaneamente ao visual padrão.
