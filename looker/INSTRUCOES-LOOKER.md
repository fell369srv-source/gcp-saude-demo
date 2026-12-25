# Looker Studio — 3 dashboards de KPIs

## Conexão
1. lookerstudio.google.com → Criar → Conector **Google Cloud SQL** (ou **BigQuery** após export).
2. Projeto/instância/banco: os criados por `infra/terraform/main.tf`.

## Dashboard 1 — Operacional
- Atendimentos por dia (série temporal)
- Atendimentos por tipo (pizza)
- Volume de extrações por dia (barra)

## Dashboard 2 — Clínico
- Condições mais frequentes extraídas (barra horizontal)
- Score médio de confiança por condição (indicador)
- Distribuição de gravidade (leve/moderada/grave)

## Dashboard 3 — Técnico
- Confiança média por modelo (indicador)
- Taxa de validação humano: validado=true / total (indicador)
- Custo e latência por extração (a partir dos logs do pipeline)

## Consultas de apoio (SQL)
```sql
SELECT condicao, count(*) AS n, avg(confianca) AS conf_media
FROM extracoes_clinicas GROUP BY condicao ORDER BY n DESC;

SELECT a.data, count(*) AS atendimentos
FROM atendimentos a GROUP BY a.data ORDER BY a.data;
```
