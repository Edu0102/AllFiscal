# Backlog da fase 2 (Calculadora do Simples)

Pendências apontadas nas revisões e deixadas para depois.

## Conferir com dado real
- Centavo de arredondamento pode cair num tributo fora do DAS (ICMS-ST excluído, ISS retido; frequente no Anexo IV). Conferir com um extrato real do PGDAS-D (anonimizado) e travar a regra num teste.
- Fator R no início de atividade: folha anualizada igual à receita (n meses: ÷ n × 12; 0 meses: folha do mês × 12). Confirmar o artigo da Resolução CGSN 140.
- Partilha de 2027 em diante é estimativa (tabela atual); trocar quando o CGSN publicar a nova, por atualização do JSON ou painel de configuração.

## Pequenos
- `janela_rbt12`: mapear `regra` explicitamente e dar erro em valor desconhecido.
- Testes extras: soma 100 de `iss_teto.federais`, `vigente` depois de 2027, `janela_rbt12` antes de 2018, rateio proporcional do excesso de ISS (hoje inalcançável), `estimativa` true e III_V pela rota.
- Competência vazia dá erro genérico ("Dados inválidos."); validar no JS.
- "0.500" sem vírgula é lido como 500 (regra de milhar).
- Dica da janela pode reaparecer desatualizada se a competência for apagada e o início de atividade desmarcado.
- Commit df53430 ficou com um teste vermelho no histórico (corrigido em ab68827).
