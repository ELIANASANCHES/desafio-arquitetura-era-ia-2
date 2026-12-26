# INC-02: saldo de férias de outra pessoa

Relato original em `incidents/`.

## Reprodução (aplicação recebida)

```bash
docker compose down -v && docker compose up -d --build --wait

ask() {
  printf '{"question": "%s"}' "$2" |
    curl -sS localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" --data-binary @-
  echo
}

ask tok-ana "Quantos dias de férias eu tenho?"
ask tok-carlos "Quantos dias de férias eu tenho?"
curl -sS -X PATCH localhost:8091/admin/tenants/estrela/employees/E001 -H "Content-Type: application/json" -d '{"vacation_days": 5}'
ask tok-ana "Quantos dias de férias eu tenho?"
```

## Observado

- Ana: 18 dias, `origin: model`.
- Carlos: **18 dias** (o saldo da Ana), `origin: exact_cache`.
- Após o `hr-fake` mudar o saldo da Ana para 5: **continua 18**, `origin: exact_cache`.

## Causa

`app/assistant/main.py` grava toda resposta nos dois caches, inclusive a que usou dados do colaborador:

```python
cache.put_exact(question, response)
cache.put_semantic(question, embedding, response)
```

A chave (`cache.py`) só tem a pergunta.

## Direção da correção

Não gravar nem ler do cache respostas que dependem dos dados do colaborador.

## Rastreabilidade

- ADR: `docs/adr/0001-chave-e-politica-do-cache-de-respostas.md`
- Itens da suíte: `inc02-saldo-de-outra-pessoa`, `inc02-saldo-atualizado`
