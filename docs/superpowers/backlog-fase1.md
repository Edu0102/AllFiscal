# Pendências deixadas pela fase 1

Itens menores apontados nas revisões que não bloquearam a fase 1. Cada plano futuro deve puxar os
da sua fase.

## Antes da fase que primeiro precisar
- **Fase 2/4 — tarefas:** registro de tarefas cresce sem limite; criar `descartar_temporarios()` único
  (banco_temp + pasta_temp + tarefas concluídas) usado pelo vigia, pelo Sair e na abertura.
- **Fase 3 — Sair:** aguardar (join curto) tarefas em andamento antes de encerrar, pois threads daemon
  podem morrer no meio de mover arquivos; limpar temp só depois de parar o servidor.
- **Fase 3 — rotas de tarefa:** escrever teste positivo de `GET /api/tarefas/{id}` e cancelar com a
  primeira tarefa real; componente JS de barra de progresso (ainda não existe).
- **Fase 4 — banco_temp:** `_descartar` deve zerar o estado em `finally` mesmo se fechar/apagar falhar.
- **Fase 4/5 — log:** mascarar qualquer token de 14 caracteres que passe em `validar_cnpj`
  (CNPJ alfanumérico com menos de 8 dígitos não é pego hoje); guardar `formatException` contra
  chamada fora de `except`.
- **Fase 3 — navegador de pastas:** `\\servidor` sem compartilhamento mostra "verifique a rede";
  NUL no caminho dá 500; WinError 123 mostra mensagem de rede; respostas fora de ordem; limpar o campo
  e clicar "Usar" grava vazio.

## Pode esperar
- `ler_lock` não confere a identidade da instância em `/saude` (só relevante em servidor RDS).
- `sessao.bin` gravado sem escrita atômica (corrompido = só gera token novo).
- Escolha de colunas na lista colada: preferir célula com CNPJ válido e nome com letras.
- Dependências de runtime sem versão fixa (build não reprodutível).
- Ícone da bandeja com fonte pequena; foco no modal (passe de CSS, fase 9).
- `/docs` do FastAPI desligado (Swagger vem de CDN); dá para servir os arquivos localmente.
