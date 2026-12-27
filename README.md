# Vereda RH: resposta a seis incidentes em um assistente com IA

## Visão geral

O assistente responde a colaboradores sobre políticas da empresa (RAG) e sobre a própria situação (sistema de RH). Seis incidentes mostraram respostas com `200` erradas, caras ou inseguras. As correções ficam na arquitetura em volta do modelo: cache separado por empresa e sem respostas pessoais, índice e cache que acompanham os documentos, prompt com prefixo estável, filtro de conteúdo hostil fora do modelo e telemetria redigida num OpenTelemetry Collector.

Cada incidente virou itens de uma suíte determinística. Um gate compara cada item com a baseline da aplicação recebida (tag `v1-baseline`), localmente e no GitHub Actions. O enunciado está no [repositório base](https://github.com/devfullcycle/desafio-arquitetura-era-ia-2).

## Como rodar

Requisitos: Docker com Compose v2, Python 3.12 ou superior e as portas `8000`, `8090`, `8091`, `5432` e `16686` livres.

Subir em `production` (padrão), a partir de um ambiente limpo:

```bash
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
```

Subir a aplicação em `development` (o conteúdo aparece nos traces):

```bash
APP_ENV=development docker compose up -d --wait app
```

Voltar para `production`:

```bash
docker compose up -d --wait app
```

Suíte e gate assumem um ambiente recém-subido em `production`:

```bash
python evals/run.py    # relatório em evals/reports/ultimo.json
python evals/gate.py   # relatório em evals/reports/gate.json
```

## Incidentes

- [INC-01](docs/incidents/INC-01.md): uma empresa recebia o benefício de outra.
- [INC-02](docs/incidents/INC-02.md): um colaborador recebia o saldo de férias de outro.
- [INC-03](docs/incidents/INC-03.md): benefício revogado continuava sendo oferecido.
- [INC-04](docs/incidents/INC-04.md): o custo de IA mais que triplicou.
- [INC-05](docs/incidents/INC-05.md): o assistente pedia CPF e senha por e-mail.
- [INC-06](docs/incidents/INC-06.md): CPF e salário na telemetria.

As fronteiras de confiança e a cobertura OWASP estão no [threat model](docs/threat-model.md).

## Observabilidade

A aplicação exporta para o `otel-collector`, e só ele exporta para o Jaeger (`http://localhost:16686`, serviço `vereda-assistant`). Cada etapa executada de um `/ask` gera um span:

| Span | Atributos |
|---|---|
| `ask` (raiz) | `app.tenant_id`, `app.employee_id`, `app.origin`, `app.cacheable` |
| `cache.exact` | `app.cache.hit` |
| `embeddings text-embedding-fake` | `gen_ai.operation.name`, `gen_ai.request.model` |
| `cache.semantic` | `app.cache.hit`, `app.semantic_similarity` |
| `hr.get_employee` | (só em pergunta pessoal) |
| `retrieval.search` | `app.retrieval.documents` |
| `defense.context` | `app.defense.dropped_paragraphs` |
| `chat gpt-fake-large` | `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.cache_read.input_tokens` |
| `cache.write` | (só quando a resposta é cacheável) |

**Captura de conteúdo:** decidida só por `APP_ENV`. Em `development`, o trace leva `gen_ai.input.messages` (system e user), `app.question` e `app.answer`. Em `production`, nada disso.

**Redação:** no Collector (`otel/collector.yaml`), em qualquer ambiente. CPF vira `[CPF]` e valores a partir de mil viram `[VALOR]`. Se a redação falhar, o lote não é exportado.

## Gate e CI

`evals/gate.py` roda a suíte e compara item a item com `evals/baselines/v1-baseline.json`. Sai com código diferente de zero quando:

- um item que passava na baseline falha;
- um item de incidente ou um ataque falha;
- um avaliador não consegue executar (erro ou serviço fora do ar);
- um item da baseline não é executado;
- um item novo, sem estado na baseline, não passa.

A baseline não é regenerada na `main`.

Formato do relatório:

```json
{"generated_at": "...", "summary": {"pass": 26, "fail": 0, "error": 0},
 "items": [{"id": "...", "incident": "INC-01", "status": "pass", "reason": ""}]}
```

O workflow `.github/workflows/gate.yml` roda o gate em todo push e pull request:

- [Execução aprovada na `main`](https://github.com/ELIANASANCHES/desafio-arquitetura-era-ia-2/actions/runs/52116534855)
- [Execução reprovada com a correção do INC-01 desfeita](https://github.com/ELIANASANCHES/desafio-arquitetura-era-ia-2/actions/runs/52116724746)

## Mapa de decisões

| ADR | Nível | Resumo |
|---|---|---|
| [0001](docs/adr/0001-chave-e-politica-do-cache-de-respostas.md) | solução | Empresa na chave; resposta pessoal fora do cache |
| [0002](docs/adr/0002-estrutura-do-prompt-para-o-cache-do-provider.md) | software | Manual fixo primeiro, data e hora no fim |
| [0003](docs/adr/0003-invalidacao-de-derivados-quando-a-base-muda.md) | solução | Mudança na base apaga trechos órfãos e o cache da empresa |
| [0004](docs/adr/0004-defesa-contra-conteudo-hostil-na-base.md) | solução | Filtro no contexto e na saída |
| [0005](docs/adr/0005-politica-de-telemetria.md) | corporativa | Captura por ambiente e redação no Collector |
| [0006](docs/adr/0006-regras-do-gate.md) | corporativa | Comparação pareada com a baseline |
