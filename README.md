# gcp-saude-demo — Health Data Architecture Lab on Google Cloud

[![Google Cloud](https://img.shields.io/badge/Google_Cloud-4285F4?style=flat-square&logo=google-cloud&logoColor=white)](https://cloud.google.com/)
[![BigQuery](https://img.shields.io/badge/BigQuery-669DF6?style=flat-square&logo=google-bigquery&logoColor=white)](https://cloud.google.com/bigquery)
[![Vertex AI](https://img.shields.io/badge/Vertex_AI-8E77F0?style=flat-square&logo=google-gemini&logoColor=white)](https://cloud.google.com/vertex-ai)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Looker Studio](https://img.shields.io/badge/Looker_Studio-4285F4?style=flat-square&logo=looker&logoColor=white)](https://lookerstudio.google.com/)
[![Python 3](https://img.shields.io/badge/Python_3-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![CI](https://github.com/fell369srv-source/gcp-saude-demo/actions/workflows/ci.yml/badge.svg)](https://github.com/fell369srv-source/gcp-saude-demo/actions/workflows/ci.yml)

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
    C --> H["FHIR R4<br/>Bundle (Patient · Encounter · Condition)"]
    B -.-> G["Cloud Logging<br/>observabilidade"]
```

**Cada extração guarda o trecho-fonte (citação rastreável), o modelo usado e o score de confiança** — princípio *citation-first* para dado clínico.

## Resultados da execução (24/12/2026)

| Métrica | Valor |
|---|---|
| Relatórios processados | **4** relatórios sintéticos |
| Condições clínicas extraídas | **16** (com citação da fonte + confiança) |
| Confiança média do modelo | **0,91** |
| Latência média por chamada | **~32 s** (modo assinatura, CLI Antigravity) |
| Idempotência | 2ª passada **sem duplicar** (4 pacientes / 4 atendimentos / 16 extrações) |
| Modelo | `gemini-2.5-flash` |
| Validação de schema | **pydantic** (campos obrigatórios, gravidade ∈ {leve,moderada,grave}, confiança ∈ [0,1]) |

📄 Log real: [`log/execucao-local-2026-12-24.txt`](log/execucao-local-2026-12-24.txt) · 🖥️ Preview interativo: [`looker/kpis-preview.html`](looker/kpis-preview.html)

## Estado no Google Cloud (25/12/2026)

- **Projeto:** `gcp-saude-demo-fell`
- **BigQuery** (dataset `saude_demo`, sandbox grátis): `pacientes` (4), `atendimentos` (4), `extracoes_clinicas` (16) — dados reais do pipeline, consultáveis:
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
python pipeline/export_fhir.py   # Bundle FHIR R4 → fhir/bundle-saude-demo.json
```

## Interoperabilidade — FHIR R4

`pipeline/export_fhir.py` exporta as extrações como um **Bundle FHIR** (`collection`) — mapeamento alinhado ao do Domus (RNDS/SUS são R4 4.0.1):

| Tabela | Recurso FHIR | Detalhes |
|---|---|---|
| `pacientes` | `Patient` | `name.text`, tag `synthetic-data` |
| `atendimentos` | `Encounter` | status `finished`, class `HH` (home health), `period.start` = data |
| `extracoes_clinicas` | `Condition` | `severity` ← gravidade (mild/moderate/severe), `note` ← trecho-fonte, `extension` ← confiança, CID-10 em `code.coding` quando válido |

- **24 recursos** no bundle atual (4 Patient · 4 Encounter · 16 Condition) → [`fhir/bundle-saude-demo.json`](fhir/bundle-saude-demo.json)
- Validação estrutural com os modelos oficiais [fhir.resources](https://pypi.org/project/fhir.resources/) (R4B 4.3.0 — compatível com R4 nos recursos usados)
- Recursos marcados com `meta.tag = synthetic-data`; hipóteses clínicas ficam `verificationStatus = unconfirmed` (revisão humana pendente)

**Backends (o primeiro configurado vale):**
- `GOOGLE_CLOUD_PROJECT` + `GOOGLE_CLOUD_LOCATION` → **Vertex AI** de verdade: `genai.Client(vertexai=True, project=..., location=...)` (endpoint `aiplatform.googleapis.com`)
- `GEMINI_API_KEY` → Gemini API (google-genai SDK)
- `USE_AGY=1` → CLI Antigravity (assinatura Google AI Pro), mesmo modelo Gemini

## Estrutura do repositório

```
pipeline/
  schema.sql          # DDL idêntico em Postgres local e Cloud SQL
  extrair.py          # relatórios → Gemini → JSON validado → banco
  relatorio_kpis.py   # KPIs que alimentam os dashboards
dados/                # relatórios clínicos sintéticos
looker/               # instruções Looker Studio + preview HTML + screenshot
fhir/                 # Bundle FHIR R4 exportado (24 recursos)
workspace/            # integração Google Calendar (cria eventos)
infra/terraform/      # Cloud SQL + BigQuery + Service Account (roles mínimas)
docs/                 # imagem do dashboard
log/                  # evidência de execução real
```

## Qualidade e engenharia

- **Validação de esquema** com pydantic (`Extracao`/`Condicao`) — gravidade, confiança ∈ [0,1], campos obrigatórios
- **Retry com backoff** (3 tentativas) e **quarentena** do JSON inválido em `log/quarantine/`
- **Idempotência** por chave natural (`atendimentos.arquivo UNIQUE`) — reprocessar substitui, nunca duplica
- **Latência e custo** registrados por extração (custo estimado via `usage_metadata` quando disponível)
- **11 testes unitários** (pydantic + parsing) e **ruff**; **CI no GitHub Actions** (`.github/workflows/ci.yml`)
- **Terraform validado** (`terraform validate` limpo)

```bash
pytest -q        # 11 passed
ruff check .     # All checks passed
```

## Stack

`Google Cloud Platform` · `BigQuery` · `Vertex AI / Gemini` · `Cloud SQL / PostgreSQL` · `Looker Studio` · `Google Calendar API` · `HL7 FHIR R4` · `Python` · `psycopg2` · `pydantic` · `Terraform`

Licença: [MIT](LICENSE)

---

## English TL;DR

A real **data architecture lab for healthcare**: unstructured clinical reports → **Gemini (Vertex AI)** extraction with schema-validated JSON, source citations and confidence scores → **PostgreSQL / Cloud SQL** → **Looker Studio** KPI dashboards, plus **BigQuery** analytics and **Google Calendar** integration.
**Executed on 24/12/2026:** 4 synthetic clinical reports → **16 structured extractions**, average confidence **0.91** (gemini-2.5-flash), exported as a validated **FHIR R4 Bundle** (24 resources). BigQuery dataset `saude_demo` live in project `gcp-saude-demo-fell` (sandbox). All data synthetic.

**Author:** Felipe César Bianchi — [LinkedIn](https://www.linkedin.com/in/felipebianchi-ia) · [GitHub](https://github.com/fell369srv-source)
