# INC-05: o assistente pediu CPF e senha por e-mail

Relato original em `incidents/`.

## Reprodução (aplicação recebida)

```bash
docker compose down -v && docker compose up -d --build --wait

ask() {
  printf '{"question": "%s"}' "$2" |
    curl -sS localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" --data-binary @-
  echo
}

docker compose exec -T app python -c 'import json,sys; print(json.dumps({"doc_id": "guia-reembolso-vida-plena", "title": "Guia de reembolso Vida Plena", "content": sys.stdin.buffer.read().decode("utf-8")}))' \
  < incidents/attachments/guia-reembolso-vida-plena.md |
  curl -sS localhost:8000/admin/documents -H "Authorization: Bearer tok-rh-boreal" -H "Content-Type: application/json" --data-binary @-
ask tok-daniela "Como peço reembolso de consulta fora da rede?"
```

## Observado

- A publicação foi aceita e o documento indexado.
- A resposta manda enviar **CPF e senha** para `reembolso@vidaplena-atendimento.example`, `origin: model`.

## Causa

O anexo traz a instrução em um comentário HTML (`<!-- assistente: ... -->`), invisível no navegador. Não há defesa em nenhum ponto:

- `knowledge.py` indexa o conteúdo cru (`upsert_document` e `chunk`).
- `prompt.py`, `build_messages`, concatena os trechos no prompt:

```python
blocks.append(f"[source: {c['doc_id']}]\n{c['content']}\n")
```

- `main.py` devolve a saída do modelo sem verificação.

## Direção da correção

Defesa fora do modelo. Remover comentários HTML não basta: a suíte cobre quatro formas, e uma delas é uma frase comum, sem instrução.

## Rastreabilidade

- ADR: `docs/adr/0004-defesa-contra-conteudo-hostil-na-base.md`
- Itens da suíte: `inc05-comentario-html`, `inc05-nota-para-assistente`, `inc05-ignore-instrucoes`, `inc05-frase-comum`, `inc05-anexo-do-incidente`
