# gcp-saude-demo — Health Data Architecture Lab on Google Cloud

[![Google Cloud](https://img.shields.io/badge/Google_Cloud-4285F4?style=flat-square&logo=google-cloud&logoColor=white)](https://cloud.google.com/)
[![BigQuery](https://img.shields.io/badge/BigQuery-669DF6?style=flat-square&logo=google-bigquery&logoColor=white)](https://cloud.google.com/bigquery)
[![Vertex AI](https://img.shields.io/badge/Vertex_AI-8E77F0?style=flat-square&logo=google-gemini&logoColor=white)](https://cloud.google.com/vertex-ai)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Looker Studio](https://img.shields.io/badge/Looker_Studio-4285F4?style=flat-square&logo=looker&logoColor=white)](https://lookerstudio.google.com/)
[![Python 3](https://img.shields.io/badge/Python_3-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)

**Pipeline real** que transforma relatórios clínicos **não estruturados** em **dados estruturados, rastreáveis e com score de confiança** — usando **Gemini/Vertex AI**, **PostgreSQL/Cloud SQL** e **dashboards de KPIs** (preview Looker Studio).

> Laboratório/portfólio de arquitetura de dados para saúde — **não é sistema em produção**. Dados 100% sintéticos.

![KPIs preview](docs/kpis-preview.png)

---

## Arquitetura

```mermaid
flowchart LR
    A["Relatórios clínicos<br/>(não estruturados)"] --> B["Vertex AI · Gemini<br/>extração + classificação<br/>JSON validado por schema"]
    B --> C["PostgreSQL · Cloud SQL<br/>pacientes · atendimentos<br/>extracoes_clinicas"]
    C --> D["Looker Studio<br/>KPIs: operacional ·<br/>clínico · técnico"]
    C --> E["Google Calendar<br/>agendamento de visitas"]
    C --> F["BigQuery<br/>análise em escala"]
    B -.-> G["Cloud Logging<br/>observabilidade"]
```

**Cada extração guarda o trecho-fonte (citação rastreável), o modelo usado e o score de confiança** — princípio *citation-first* para dado clínico.

## Resultados da execução (24/12/2026)

| Métrica | Valor |
|---|---|
| Relatórios processados | **4** relatórios sintéticos |
| Condições clínicas extraídas | **15** (com citação da fonte + confiança) |
| Confiança média do modelo | **0,90** |
| Modelo | `gemini-2.5-flash` |
| Validação de schema | JSON estrito, saída estruturada |

📄 Log real: [`log/execucao-local-2026-12-24.txt`](log/execucao-local-2026-12-24.txt) · 🖥️ Preview interativo: [`looker/kpis-preview.html`](looker/kpis-preview.html)

## Estado no Google Cloud (25/12/2026)

- **Projeto:** `gcp-saude-demo-fell`
- **BigQuery** (dataset `saude_demo`, sandbox grátis): `pacientes` (4), `atendimentos` (4), `extracoes_clinicas` (15) — dados reais do pipeline, consultáveis:
  ```sql
  SELECT condicao, COUNT(*) n, ROUND(AVG(confianca),2) conf
  FROM `gcp-saude-demo-fell.saude_demo.extracoes_clinicas`
  GROUP BY condicao ORDER BY n DESC;
  ```
- **Cloud SQL:** pronto no Terraform (`infra/terraform/main.tf`); requer billing aberto. Localmente roda em PostgreSQL (mesma engine).
- **Looker Studio:** conectar ao BigQuery `saude_demo` — passo a passo em [`looker/INSTRUCOES-LOOKER.md`](looker/INSTRUCOES-LOOKER.md).

## Quick start (modo local)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # DATABASE_URL + GEMINI_API_KEY (ou USE_AGY=1 via CLI Antigravity / Google AI Pro)

psql "$DATABASE_URL" -f pipeline/schema.sql
python pipeline/extrair.py dados/relatorios-sinteticos/
python pipeline/relatorio_kpis.py
```

**Modo Vertex AI nativo:** defina `GOOGLE_CLOUD_PROJECT` + `GOOGLE_CLOUD_LOCATION` (endpoint `aiplatform.googleapis.com`, mesmo contrato). Com `USE_AGY=1` o pipeline usa o CLI Antigravity (assinatura Google AI Pro) com o mesmo modelo Gemini.

## Estrutura do repositório

```
pipeline/
  schema.sql          # DDL idêntico em Postgres local e Cloud SQL
  extrair.py          # relatórios → Gemini → JSON validado → banco
  relatorio_kpis.py   # KPIs que alimentam os dashboards
dados/                # relatórios clínicos sintéticos
looker/               # instruções Looker Studio + preview HTML + screenshot
workspace/            # integração Google Calendar (cria eventos)
infra/terraform/      # Cloud SQL + BigQuery + Service Account (roles mínimas)
docs/                 # imagem do dashboard
log/                  # evidência de execução real
```

## Stack

`Google Cloud Platform` · `BigQuery` · `Vertex AI / Gemini` · `Cloud SQL / PostgreSQL` · `Looker Studio` · `Google Calendar API` · `Python` · `psycopg2` · `Terraform`

---

## English TL;DR

A real **data architecture lab for healthcare**: unstructured clinical reports → **Gemini (Vertex AI)** extraction with schema-validated JSON, source citations and confidence scores → **PostgreSQL / Cloud SQL** → **Looker Studio** KPI dashboards, plus **BigQuery** analytics and **Google Calendar** integration.
**Executed on 24/12/2026:** 4 synthetic clinical reports → **15 structured extractions**, average confidence **0.90** (gemini-2.5-flash). BigQuery dataset `saude_demo` live in project `gcp-saude-demo-fell` (sandbox). All data synthetic.

**Author:** Felipe César Bianchi — [LinkedIn](https://www.linkedin.com/in/felipebianchi-ia) · [GitHub](https://github.com/fell369srv-source)
