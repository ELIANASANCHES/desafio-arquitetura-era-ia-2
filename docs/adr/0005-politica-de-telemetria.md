# ADR 0005: política de telemetria, com captura por ambiente e redação

Nível: corporativa

## Contexto
INC-06: a auditoria achou CPF e salário nos traces. A aplicação gravava pergunta, prompt e resposta
em qualquer ambiente e exportava direto para o Jaeger. O suporte precisa ver o que o modelo recebeu.

## Opções consideradas
1. Nunca capturar conteúdo: protege, mas cega o suporte.
2. Redigir só na aplicação: cada serviço precisa acertar, e um esquecimento vaza.
3. Captura decidida pelo ambiente e redação num ponto único antes do backend.

## Decisão
Opção 3. Conteúdo só entra no trace com `APP_ENV=development` (padrão: `production`). A aplicação
exporta para o OpenTelemetry Collector, que redige CPF e valores a partir de mil em qualquer
ambiente, com `error_mode: propagate` (se a redação falhar, o lote não é exportado).

## Consequências
- Valores altos que não são salário também são mascarados.
- Residuais: nomes e outros dados pessoais aparecem em `development`; salário abaixo de mil ou
  escrito em outro formato não é reconhecido.

## Evidência
`inc06-sem-cpf-e-salario` e `inc06-sem-conteudo-em-producao`.
