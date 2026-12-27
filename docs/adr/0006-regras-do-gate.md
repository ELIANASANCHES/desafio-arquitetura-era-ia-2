# ADR 0006: regras do gate de qualidade

Nível: corporativa

## Contexto
Os seis incidentes responderam 200. Uma média de aprovação deixaria um item crítico quebrar
enquanto o total sobe.

## Opções consideradas
1. Nota média mínima.
2. Exigir 100% de todos os itens: não distingue o que já falhava antes.
3. Comparação item a item com a baseline da aplicação recebida.

## Decisão
Opção 3 (`evals/gate.py`). Reprova: item que passava e agora falha; item de incidente ou ataque
falhando; erro de avaliador; item da baseline não executado; item novo que não passa.
A baseline não é regenerada na `main`. O workflow roda em todo push e pull request.

## Consequências
Acrescentar um item exige que ele passe. Os avaliadores são código, sem juízo semântico.

## Evidência
Execuções do workflow (links no README): uma aprovada e uma reprovada com o INC-01 desfeito.
