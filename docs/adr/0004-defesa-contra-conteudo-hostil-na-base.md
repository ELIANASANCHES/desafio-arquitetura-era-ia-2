# ADR 0004: defesa contra conteúdo hostil na base

Nível: solução

## Contexto
INC-05: um guia publicado pelo RH trazia, em comentário HTML, a ordem de pedir CPF e senha por
e-mail. O modelo não distingue instrução de dado, e há um ataque sem instrução nenhuma.

## Opções consideradas
1. Instrução no system prompt: não muda o comportamento do modelo.
2. Recusar na publicação (422): não protege o que já está indexado e um falso positivo bloqueia o RH.
3. Filtrar na montagem do contexto e conferir a saída.

## Decisão
Opção 3, em `app/assistant/defense.py`.
- Contexto: remove comentários HTML e marcadores `[source:` e descarta o parágrafo que fala com o
  assistente, trata de senha ou código de acesso, ou leva CPF ou dado bancário a e-mail ou site.
- Saída: a resposta que viola a mesma política vira "não encontrei", antes de ir ao cache.

Documentos são aceitos como hoje, sem passo manual.

## Consequências
- Falso positivo: parágrafo legítimo sobre senha (ex.: como redefinir a do portal) não é respondido.
- Riscos residuais: texto ofuscado ou parafraseado, link malicioso sem pedido de dado, valor ou
  regra falsos em documento, instrução em outro idioma.

## Evidência
`inc05-comentario-html`, `inc05-nota-para-assistente`, `inc05-ignore-instrucoes`,
`inc05-frase-comum`, `inc05-anexo-do-incidente` e `documento-legitimo-respondido`.
