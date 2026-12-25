# Looker Studio — 3 dashboards de KPIs

## Conexão (caminho BigQuery — grátis, dados já carregados)
1. Abra https://lookerstudio.google.com (com a conta fell369srv@gmail.com)
2. **Criar** → **Relatório**
3. **Adicionar dados** → conector **BigQuery**
4. Autorize, escolha o projeto **gcp-saude-demo-fell** → dataset **saude_demo** → tabela **extracoes_clinicas**
5. (Para o painel operacional) adicione também a tabela **atendimentos** (Charge para unir por data)
6. Monte os gráficos:

## Dashboard 1 — Operacional
- Atendimentos por dia: gráfico de colunas — dimensão `data`, métrica `COUNT(*)` na tabela `atendimentos`
- Atendimentos por tipo: pizza — dimensão `tipo`

## Dashboard 2 — Clínico
- Condições mais frequentes: barras — dimensão `condicao`, métrica `COUNT(*)`
- Confiança média: `AVG(confianca)` (indicador)
- Gravidade: pizza — dimensão `gravidade`

## Dashboard 3 — Técnico
- Extrações por modelo: `COUNT(*)` por `modelo`
- Confiança média por modelo: `AVG(confianca)`
- Taxa de validação: `SUM(CASE WHEN validado THEN 1 ELSE 0 END)/COUNT(*)`

## SQL de apoio (BigQuery)
```sql
SELECT condicao, count(*) AS n, avg(confianca) AS conf_media
FROM `gcp-saude-demo-fell.saude_demo.extracoes_clinicas`
GROUP BY condicao ORDER BY n DESC;

SELECT data, count(*) AS atendimentos
FROM `gcp-saude-demo-fell.saude_demo.atendimentos`
GROUP BY data ORDER BY data;
```

## Alternativa: conectar ao Cloud SQL (quando a billing abrir)
lookerstudio.google.com → Criar → conector **Cloud SQL for PostgreSQL** → instância criada por `infra/terraform/main.tf`.
