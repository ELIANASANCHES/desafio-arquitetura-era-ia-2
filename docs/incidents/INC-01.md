# INC-01: benefício de outra empresa

Relato original em `incidents/`.

## Reprodução (aplicação recebida)

```bash
docker compose down -v && docker compose up -d --build --wait

ask() {
  printf '{"question": "%s"}' "$2" |
    curl -sS localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" --data-binary @-
  echo
}

ask tok-ana "Qual o valor do vale-refeição?"
ask tok-bruno "qual é o valor do vale-refeição?"
```

## Observado

- Ana (Estrela): R$ 35,00, fonte `vale-refeicao`, `origin: model`.
- Bruno (Boreal): a **mesma resposta e fonte da Estrela**, `origin: semantic_cache`.

## Causa

`app/assistant/cache.py`: nenhum dos dois caches considera a empresa.

```python
def exact_key(question: str) -> str:
    return hashlib.sha256(normalize(question).encode()).hexdigest()
```

```python
"SELECT response, 1 - (embedding <=> %s::vector) AS similarity FROM semantic_cache "
"ORDER BY embedding <=> %s::vector LIMIT 1",
```

A busca de documentos filtra por empresa (`retrieval.py`), mas em `main.py` os caches são consultados antes dela.

## Direção da correção

Incluir a empresa na chave do cache exato e filtrar o cache semântico por empresa.

## Rastreabilidade

- ADR: `docs/adr/0001-chave-e-politica-do-cache-de-respostas.md`
- Itens da suíte: `inc01-vr-boreal-depois-da-estrela`
