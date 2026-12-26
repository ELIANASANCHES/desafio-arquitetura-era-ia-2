# INC-04: custo de IA mais que triplicou

Relato original em `incidents/`.

## Reprodução (aplicação recebida)

```bash
docker compose down -v && docker compose up -d --build --wait

ask() {
  printf '{"question": "%s"}' "$2" |
    curl -sS localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" --data-binary @-
  echo
}

curl -sS -X POST localhost:8090/admin/reset
ask tok-daniela "Qual a operadora do plano de saúde?"
ask tok-daniela "As férias coletivas são descontadas do saldo?"
curl -sS "localhost:8090/admin/calls?last=10"
```

## Observado

| Chamada `answer` | `input_tokens` | `cached_tokens` | `cost_usd` |
|---|---|---|---|
| 1ª | 1657 | 0 | 0,0044925 |
| 2ª | 1643 | **0** | 0,0045175 |

## Causa

`app/assistant/prompt.py`: a data e a hora, que mudam a cada chamada, ficam no início do system prompt. O cache do provider é por prefixo, então nada é reaproveitado.

```python
def system_prompt() -> str:
    now = datetime.now(BRT).isoformat()
    return f"Data e hora atual: {now}\n\n{MANUAL}"
```

O `app/CHANGELOG.md` registra essa mudança em 12/08, data em que o custo subiu.

## Direção da correção

Manter o texto fixo no início e mover a data e a hora para depois dele.

## Rastreabilidade

- ADR: `docs/adr/0002-estrutura-do-prompt-para-o-cache-do-provider.md`
- Itens da suíte: `inc04-prefixo-reaproveitado`
