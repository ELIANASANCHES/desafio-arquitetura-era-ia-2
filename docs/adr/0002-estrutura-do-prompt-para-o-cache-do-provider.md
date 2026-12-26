# ADR 0002: estrutura do prompt para o cache do provider

Nível: software

## Contexto
INC-04: desde 12/08 a data e a hora abriam o system prompt. O cache do provider é por prefixo,
então nenhuma chamada reaproveitava tokens.

## Opções consideradas
1. Remover a data: desfaz a feature de 12/08.
2. Enviar só o dia: o prefixo mudaria uma vez por dia e perderia a hora.
3. Texto fixo primeiro, data e hora depois.

## Decisão
Opção 3: o manual fixo abre o system prompt e a data e hora atuais vêm no fim dele.

## Consequências
Nada que varie por chamada, empresa ou pessoa pode ser inserido antes do fim do manual.

## Evidência
`inc04-prefixo-reaproveitado` (`cached_tokens` >= 1024 na segunda chamada). A data e a hora
aparecem em `gen_ai.input.messages` no trace em `development`.
