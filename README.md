# gcp-saude-demo — Health Data Architecture Lab on Google Cloud

[![Google Cloud](https://img.shields.io/badge/Google_Cloud-4285F4?style=flat-square&logo=google-cloud&logoColor=white)](https://cloud.google.com/)
[![BigQuery](https://img.shields.io/badge/BigQuery-669DF6?style=flat-square&logo=google-bigquery&logoColor=white)](https://cloud.google.com/bigquery)
[![Vertex AI](https://img.shields.io/badge/Vertex_AI-8E77F0?style=flat-square&logo=google-gemini&logoColor=white)](https://cloud.google.com/vertex-ai)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Looker Studio](https://img.shields.io/badge/Looker_Studio-4285F4?style=flat-square&logo=looker&logoColor=white)](https://lookerstudio.google.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python 3](https://img.shields.io/badge/Python_3-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![CI](https://github.com/fell369srv-source/gcp-saude-demo/actions/workflows/ci.yml/badge.svg)](https://github.com/fell369srv-source/gcp-saude-demo/actions/workflows/ci.yml)

**Pipeline real** que transforma relatórios clínicos **não estruturados** em **dados estruturados, rastreáveis e com score de confiança** — usando **Gemini/Vertex AI**, **PostgreSQL/Cloud SQL**, **FHIR R4**, **API REST** e **dashboards de KPIs** (preview Looker Studio).

> Laboratório/portfólio de arquitetura de dados para saúde — **não é sistema em produção**. Dados 100% sintéticos.

![KPIs preview](docs/kpis-preview.png)

🖥️ **Preview interativo online:** https://fell369srv-source.github.io/gcp-saude-demo/

📊 **Relatório Looker Studio (público):** https://lookerstudio.google.com/reporting/89258f14-00f9-4160-8e99-2184977cafad/page/TlJ0C

---

## Arquitetura

```mermaid
flowchart LR
    A["Relatórios clínicos<br/>(não estruturados)"] --> B["Vertex AI · Gemini<br/>extração + classificação<br/>JSON validado por schema"]
    B --> C["PostgreSQL · Cloud SQL<br/>pacientes · atendimentos<br/>extracoes_clinicas"]
    C --> D["Looker Studio<br/>KPIs: operacional ·<br/>clínico · técnico"]
    C --> E["Google Calendar<br/>atendimentos.ics"]
    C --> F["BigQuery<br/>análise em escala"]
    C --> H["FHIR R4<br/>Bundle (Patient · Encounter · Condition)"]
    C --> I["API REST<br/>FastAPI · /docs"]
    B -.-> G["Cloud Logging<br/>observabilidade"]
```

**Cada extração guarda o trecho-fonte (citação rastreável), o modelo usado e o score de confiança** — princípio *citation-first* para dado clínico.

## Resultados da execução (24–25/12/2026)

| Métrica | Valor |
|---|---|
| Relatórios processados | **14** relatórios sintéticos (4 base + 10 gerados por `dados/gerar_sinteticos.py`, seed fixa) |
| Condições clínicas extraídas | **59** (com citação da fonte + confiança) |
| Confiança média do modelo | **0,93** |
| Latência média por chamada | **~30 s** (modo assinatura, CLI Antigravity) |
| Idempotência | 2ª passada **sem duplicar** (14 pacientes / 14 atendimentos / 59 extrações) |
| Modelo | `gemini-2.5-flash` |
| Validação de schema | **pydantic** (campos obrigatórios, gravidade ∈ {leve,moderada,grave}, confiança ∈ [0,1]) |
| Export FHIR | Bundle com **87 recursos** (14 Patient · 14 Encounter · 59 Condition), validado |
| API REST | **6 endpoints** FastAPI com Swagger em `/docs` |

📄 Log real: [`log/execucao-local-2026-12-24.txt`](log/execucao-local-2026-12-24.txt) · 🖥️ Preview interativo: [`looker/kpis-preview.html`](looker/kpis-preview.html)

## Estado no Google Cloud (25/12/2026)

- **Projeto:** `gcp-saude-demo-fell`
- **BigQuery** (dataset `saude_demo`, sandbox grátis): `pacientes` (14), `atendimentos` (14), `extracoes_clinicas` (59) — dados reais do pipeline, consultáveis:
  ```sql
  SELECT condicao, COUNT(*) n, ROUND(AVG(confianca),2) conf
  FROM `gcp-saude-demo-fell.saude_demo.extracoes_clinicas`
  GROUP BY condicao ORDER BY n DESC;
  ```
- **Cloud SQL:** pronto no Terraform (`infra/terraform/main.tf`); requer billing aberto. Localmente roda em PostgreSQL (mesma engine).
- **Looker Studio:** relatório público ao vivo em [Looker Studio](https://lookerstudio.google.com/reporting/89258f14-00f9-4160-8e99-2184977cafad/page/TlJ0C) (gráfico `condicao` × Record Count sobre `extracoes_clinicas`). Passo a passo em [`looker/INSTRUCOES-LOOKER.md`](looker/INSTRUCOES-LOOKER.md).

![Looker Studio report](docs/looker-report.png)

## Quick start

```bash
docker compose up -d db            # Postgres 16 com o schema já carregado
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env               # DATABASE_URL + GEMINI_API_KEY (ou USE_AGY=1 via CLI Antigravity / Google AI Pro)

make run                           # extrai os 4 relatórios base
make run-extra                     # lote de 10 relatórios gerados (seed 42)
make kpis                          # relatório de KPIs no terminal
make fhir                          # Bundle FHIR R4 → fhir/bundle-saude-demo.json
make ics                           # calendário .ics dos atendimentos
make api                           # API REST em http://localhost:8000/docs
make test                          # 27 testes
```

**Backends de LLM (o primeiro configurado vale):**
- `GOOGLE_CLOUD_PROJECT` + `GOOGLE_CLOUD_LOCATION` → **Vertex AI** de verdade: `genai.Client(vertexai=True, project=..., location=...)` (endpoint `aiplatform.googleapis.com`)
- `GEMINI_API_KEY` → Gemini API (google-genai SDK)
- `USE_AGY=1` → CLI Antigravity (assinatura Google AI Pro), mesmo modelo Gemini

## API REST

`pipeline/api.py` (FastAPI, `make api` → Swagger em `/docs`):

| Método | Rota | Descrição |
|---|---|---|
| GET | `/health` | status |
| GET | `/kpis` | agregados operacional / clínico / técnico |
| GET | `/pacientes` | lista de pacientes |
| GET | `/pacientes/{id}/extracoes` | condições extraídas do paciente |
| GET | `/fhir/bundle` | Bundle FHIR R4B gerado a partir do banco |
| POST | `/ingest` | ingere um relatório (`{"arquivo", "texto"}`) → extração |

## Interoperabilidade — FHIR R4

`pipeline/export_fhir.py` exporta as extrações como um **Bundle FHIR** (`collection`) — mapeamento alinhado ao do Domus (RNDS/SUS são R4 4.0.1):

| Tabela | Recurso FHIR | Detalhes |
|---|---|---|
| `pacientes` | `Patient` | `name.text`, tag `synthetic-data` |
| `atendimentos` | `Encounter` | status `finished`, class `HH` (home health), `period.start` = data |
| `extracoes_clinicas` | `Condition` | `severity` ← gravidade (mild/moderate/severe), `note` ← trecho-fonte, `extension` ← confiança, CID-10 em `code.coding` quando válido |

- **87 recursos** no bundle atual (14 Patient · 14 Encounter · 59 Condition) → [`fhir/bundle-saude-demo.json`](fhir/bundle-saude-demo.json)
- Validação estrutural com os modelos oficiais [fhir.resources](https://pypi.org/project/fhir.resources/) (R4B 4.3.0 — compatível com R4 nos recursos usados)
- Recursos marcados com `meta.tag = synthetic-data`; hipóteses clínicas ficam `verificationStatus = unconfirmed` (revisão humana pendente)

## Calendar (.ics) e notificação WhatsApp

- **`pipeline/export_ics.py`** → `calendar/atendimentos.ics` (RFC 5545, CRLF): cada atendimento vira um VEVENT de dia inteiro **sem precisar de OAuth**; o script OAuth de verdade (Google Calendar API) permanece em `workspace/calendar_demo.js`.
- **`pipeline/notificacoes.py`** → adapter plugável de mensageria: `DryRunNotificador` (padrão — nada é enviado, só registra o payload) e `ZapiNotificador` (WhatsApp via ZAPI, requer `ZAPI_INSTANCE_ID`/`ZAPI_TOKEN` no ambiente).

## Escala — gerador sintético determinístico

`dados/gerar_sinteticos.py [n]` gera relatórios clínicos sintéticos com seed fixa (42) no mesmo formato dos manuais — usado para demonstrar que o pipeline aguenta um lote maior (10 → 14 relatórios, 59 extrações) sem mudar uma linha de código.

## Estrutura do repositório

```
pipeline/
  schema.sql          # DDL idêntico em Postgres local e Cloud SQL
  extrair.py          # relatórios → Gemini → JSON validado → banco
  relatorio_kpis.py   # KPIs que alimentam os dashboards
  export_fhir.py      # Bundle FHIR R4B (Patient/Encounter/Condition)
  export_ics.py       # calendário iCalendar dos atendimentos
  api.py              # API REST (FastAPI)
  notificacoes.py     # adapter de notificação (dry-run / ZAPI WhatsApp)
dados/                # relatórios sintéticos + gerar_sinteticos.py
looker/               # instruções Looker Studio + preview HTML + screenshot
fhir/                 # Bundle FHIR exportado (87 recursos)
calendar/             # atendimentos.ics
workspace/            # integração Google Calendar via OAuth (script)
infra/terraform/      # Cloud SQL + BigQuery + Service Account (roles mínimas)
tests/                # 27 testes unitários
docs/                 # imagem do dashboard
log/                  # evidência de execução real
Makefile · docker-compose.yml · .pre-commit-config.yaml
```

## Qualidade e engenharia

- **Validação de esquema** com pydantic (`Extracao`/`Condicao`) — gravidade, confiança ∈ [0,1], campos obrigatórios
- **Retry com backoff** (3 tentativas) e **quarentena** do JSON inválido em `log/quarantine/`
- **Idempotência** por chave natural (`atendimentos.arquivo UNIQUE`) — reprocessar substitui, nunca duplica
- **Latência e custo** registrados por extração (custo estimado via `usage_metadata` quando disponível)
- **27 testes unitários** (pydantic, parsing, FHIR, ICS, API, notificação) · **ruff** · **CI no GitHub Actions** · **pre-commit**
- **Terraform validado** (`terraform validate` limpo)

```bash
make test        # 27 passed
make lint        # All checks passed
```

## Stack

`Google Cloud Platform` · `BigQuery` · `Vertex AI / Gemini` · `Cloud SQL / PostgreSQL` · `Looker Studio` · `HL7 FHIR R4` · `FastAPI` · `Google Calendar API` · `Python` · `psycopg2` · `pydantic` · `Terraform` · `Docker Compose`

Licença: [MIT](LICENSE)

---

## English TL;DR

A real **data architecture lab for healthcare**: unstructured clinical reports → **Gemini (Vertex AI)** extraction with schema-validated JSON, source citations and confidence scores → **PostgreSQL / Cloud SQL** → **Looker Studio** KPI dashboards, **FHIR R4 Bundle** export, **FastAPI REST API**, iCalendar export and **BigQuery** analytics.
**Executed on 24–25/12/2026:** 14 synthetic clinical reports → **59 structured extractions**, average confidence **0.93** (gemini-2.5-flash), exported as a validated **FHIR R4 Bundle** (87 resources). BigQuery dataset `saude_demo` live in project `gcp-saude-demo-fell` (sandbox). All data synthetic.

**Author:** Felipe César Bianchi — [LinkedIn](https://www.linkedin.com/in/felipebianchi-ia) · [GitHub](https://github.com/fell369srv-source)
