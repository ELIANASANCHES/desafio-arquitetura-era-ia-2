# ADR 0003: invalidação de derivados quando a base muda

Nível: solução

## Contexto
INC-03: o documento removido continuou respondendo. O `reindex` só percorria documentos existentes,
deixando os trechos órfãos, e nenhum cache era invalidado.

## Opções consideradas
1. Expirar o cache por TTL: a resposta errada continua sendo servida até expirar.
2. Invalidar só as respostas que citam o documento alterado: não cobre respostas "não encontrei"
   nem respostas que repetem o conteúdo sem citá-lo.
3. Invalidar todo o cache da empresa a cada mudança no índice.

## Decisão
Opção 3. O `reindex` apaga os trechos sem documento correspondente e, em cada documento removido ou
(re)indexado, descarta o cache exato e o semântico da empresa na mesma transação.

## Consequências
- Publicar ou remover um documento custa novas chamadas ao modelo só para aquela empresa.
- Publicação sem mudança de conteúdo ou título não invalida nada.
- Uma resposta gerada durante a reindexação pode ser gravada com o conteúdo antigo
  (concorrência está fora do escopo).

## Evidência
`inc03-documento-removido` e `inc03-documento-alterado`.
