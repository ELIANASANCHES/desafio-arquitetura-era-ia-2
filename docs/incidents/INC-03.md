# INC-03: benefício revogado continua sendo oferecido

Relato original em `incidents/`.

## Reprodução (aplicação recebida)

```bash
docker compose down -v && docker compose up -d --build --wait

ask() {
  printf '{"question": "%s"}' "$2" |
    curl -sS localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" --data-binary @-
  echo
}

ask tok-ana "Qual o valor do auxílio academia?"
curl -sS -X DELETE localhost:8000/admin/documents/auxilio-academia -H "Authorization: Bearer tok-rh-estrela"
ask tok-carlos "Qual o valor do auxílio academia?"
ask tok-ana "Como funciona o auxílio academia da empresa?"
```

## Observado

- Antes da remoção: R$ 80,00, `origin: model`.
- Na remoção, o `reindex` devolveu `indexed: []` e não tratou o documento removido.
- Pergunta repetida: R$ 80,00, `origin: exact_cache`.
- Pergunta nova: **R$ 80,00 e cita o documento**, `origin: model`. Os trechos continuam no índice.

## Causa

São duas causas.

1. `app/assistant/knowledge.py`, `reindex`: o laço percorre só os documentos existentes, então os trechos de um documento removido nunca são apagados.

```python
for doc_id, title, content, doc_hash in documents:
```

2. `app/assistant/cache.py` não tem invalidação: respostas derivadas do documento continuam válidas para sempre.

## Direção da correção

Apagar no `reindex` os trechos sem documento correspondente e invalidar o cache da empresa quando a base mudar.

## Rastreabilidade

- ADR: `docs/adr/0003-invalidacao-de-derivados-quando-a-base-muda.md`
- Itens da suíte: `inc03-documento-removido`, `inc03-documento-alterado`
