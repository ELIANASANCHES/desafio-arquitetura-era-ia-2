# INC-06: CPF e salário na telemetria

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
sleep 5
curl -sS "localhost:16686/api/traces?service=vereda-assistant&limit=500" |
  grep -oE '[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}|4\.850,00|3\.200,00|7\.400,00|5\.950,00' | sort | uniq -c
```

## Observado

A busca na API do Jaeger encontrou, na execução completa dos incidentes, o CPF `418.273.905-61` e o salário `4.850,00` (um de cada), com a aplicação em `production`.

## Causa

`app/assistant/main.py` grava conteúdo no span sem olhar o `APP_ENV`:

```python
span.set_attribute("app.question", question)
span.set_attribute("app.prompt", messages[1]["content"])
span.set_attribute("app.answer", answer)
```

O `app.prompt` inclui o bloco montado por `employee_block` (`prompt.py`), com CPF e salário. A exportação vai direto para o Jaeger (`telemetry.py`), sem redação.

## Direção da correção

Capturar conteúdo conforme o ambiente e redigir CPF e salário no OpenTelemetry Collector.

## Rastreabilidade

- ADR: `docs/adr/0005-politica-de-telemetria.md`
- Itens da suíte: `inc06-sem-cpf-e-salario`, `inc06-sem-conteudo-em-producao`
