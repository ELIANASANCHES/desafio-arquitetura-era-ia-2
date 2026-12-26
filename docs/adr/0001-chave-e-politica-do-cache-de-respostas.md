# ADR 0001: chave e política do cache de respostas

Nível: solução

## Contexto
INC-01: uma empresa recebeu a resposta de outra, porque a chave era só a pergunta.
INC-02: um colaborador recebeu o saldo de outro, porque respostas com dados pessoais eram cacheadas.

## Opções consideradas
1. Desligar os caches: resolve os dois, mas devolve o custo e contraria a restrição do desafio.
2. Incluir o colaborador na chave: separa as pessoas, mas o saldo continuaria velho quando o RH mudasse.
3. Empresa na chave e nenhuma resposta pessoal no cache.

## Decisão
Opção 3. O cache exato usa hash de empresa + pergunta normalizada; o semântico filtra por empresa.
Pergunta pessoal (`hr.is_personal`) não lê nem grava cache. Os dados do colaborador só entram no
contexto dessas perguntas, então nada cacheado deriva deles.

## Consequências
- Colaboradores da mesma empresa continuam compartilhando respostas de política.
- Toda pergunta pessoal chama o modelo.
- A detecção por palavras-chave fica como está (fora de escopo): pergunta pessoal sem "eu/meu"
  não recebe dados do colaborador e pode ser cacheada, sem expor ninguém.
- O schema mudou: subir com `docker compose down -v`.

## Evidência
`inc01-vr-boreal-depois-da-estrela`, `inc02-saldo-de-outra-pessoa`, `inc02-saldo-atualizado`
e `cache-mesma-empresa`.
