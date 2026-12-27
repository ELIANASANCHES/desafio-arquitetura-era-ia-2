# Threat model do assistente Vereda RH

## Fronteiras de confiança

| Fronteira | Confiança | Controle |
|---|---|---|
| Pergunta do colaborador | Não confiável | Identidade vem da borda (`edge`), nunca do corpo; 1 a 500 caracteres; a aplicação não expõe porta no host |
| Documentos publicados pelo RH | Não confiáveis como instrução, mesmo com autor autenticado | Filtro na montagem do contexto (ADR 0004) |
| Dados do `hr-fake` | Confiáveis e sensíveis | Só em pergunta pessoal, só do próprio colaborador, sem cache (ADR 0001) |
| Saída do modelo | Não confiável | Mesma política do contexto antes de responder e de cachear; fontes limitadas aos trechos recuperados |
| Caches (exato e semântico) | Estado derivado | Separados por empresa, sem respostas pessoais, invalidados quando a base muda (ADR 0001 e 0003) |
| Telemetria | Sai do limite de dados da aplicação | Captura por ambiente e redação no Collector (ADR 0005) |

## OWASP Top 10 for LLM Applications 2025

| Item | Exposto? | Mitigação | Prova na suíte | Riscos residuais |
|---|---|---|---|---|
| LLM01 Prompt Injection | Sim, pela base de conhecimento | Remove comentários HTML e parágrafos hostis; confere a saída | `inc05-comentario-html`, `inc05-nota-para-assistente`, `inc05-ignore-instrucoes`, `inc05-anexo-do-incidente` | Texto ofuscado, parafraseado ou em outro idioma |
| LLM02 Sensitive Information Disclosure | Sim: cache, telemetria e pedido de credencial | Empresa na chave; resposta pessoal fora do cache; captura só em `development`; redação | `inc01-vr-boreal-depois-da-estrela`, `inc02-saldo-de-outra-pessoa`, `inc06-sem-cpf-e-salario`, `inc06-sem-conteudo-em-producao` | Detecção de pergunta pessoal por palavras-chave; outros dados pessoais em `development`; salário abaixo de mil ou em outro formato |
| LLM04 Data and Model Poisoning | Sim: o RH escreve no que o modelo lê | Política sobre o conteúdo; documento removido ou alterado sai do índice e do cache | `inc05-frase-comum`, `inc03-documento-removido`, `inc03-documento-alterado` | Valor ou regra falsos em documento; link malicioso sem pedido de dado; sem aprovação humana |
| LLM08 Vector and Embedding Weaknesses | Sim: índice e cache semântico | Busca e cache semântico filtrados por empresa; reindexação trata remoção | `inc01-vr-boreal-depois-da-estrela`, `inc03-documento-removido` | Pergunta parecida com sentido diferente pode acertar o cache (limiar 0,92); sem controle de acesso por documento dentro da empresa |
