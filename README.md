# gcp-saude-demo — Laboratório de Arquitetura de Dados em Google Cloud para Saúde

Projeto **demonstrador** (laboratório pessoal, dados 100% sintéticos) que materializa a arquitetura
de referência citada no currículo para a vaga de **Arquiteto(a) de Dados Sênior | Google Cloud | IA Generativa**:

```
Relatórios clínicos não estruturados (TXT/PDF)
        │
        ▼
  [Vertex AI — Gemini]  extração + classificação → JSON estruturado validado
        │                          (citação de origem + score de confiança)
        ▼
  [Cloud SQL — PostgreSQL]  dados estruturados (pacientes, atendimentos, extrações)
        │
        ├──▶ [Looker Studio] dashboards de KPIs operacionais, clínicos e técnicos
        ├──▶ [Google Calendar API] agendamento de visitas a partir do dado extraído
        └──▶ [BigQuery + Cloud Logging] análise em escala e observabilidade
```

## O que este laboratório demonstra
1. Pipeline de processamento de **dados clínicos não estruturados → estruturados** com LLM (Vertex AI / Gemini), com saída JSON validada por schema, rastreio da fonte e score de confiança.
2. Camada transacional em **Cloud SQL (PostgreSQL)** — o mesmo DDL roda em Postgres local (dev) ou Cloud SQL (GCP).
3. **Looker Studio**: dashboards de KPIs operacionais (atendimentos/dia, tempo de resposta), clínicos (condições mais extraídas, score médio de confiança) e técnicos (custo/latência por extração, taxa de validação).
4. **Integração Google Workspace**: criação de eventos no Google Calendar a partir dos atendimentos extraídos.
5. **Observabilidade**: logs estruturados por execução (equivalente prático do Cloud Logging).

## Status
Laboratório/Portfólio — **não é sistema em produção**. Dados sintéticos gerados para demonstração.

**✅ EXECUTADO EM 24/12/2026 (modo local):** pipeline real rodou ponta a ponta — 4 relatórios sintéticos → Gemini (gemini-2.5-flash, via assinatura Google AI Pro) → 15 extrações clínicas estruturadas com citação de origem e score de confiança → PostgreSQL (mesma engine do Cloud SQL). KPIs: confiança média 0,90. Log: `log/execucao-local-2026-12-24.txt` · Preview dos dashboards: `looker/kpis-preview.html`. O backend `agy` (CLI Antigravity) usa o mesmo modelo Gemini; com `GEMINI_API_KEY` (ou projeto GCP + Vertex AI) o mesmo código roda sem alteração.

## Quick start (modo local, sem GCP)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # preencha GEMINI_API_KEY (Google AI Studio) e DATABASE_URL
psql "$DATABASE_URL" -f pipeline/schema.sql
python pipeline/extrair.py dados/relatorios-sinteticos/
python pipeline/relatorio_kpis.py   # imprime os KPIs que alimentam o Looker
```

## Modo GCP nativo
1. `infra/terraform/main.tf` cria: instância Cloud SQL (Postgres), dataset BigQuery e Service Account com roles mínimas (roles/cloudsql.client, roles/bigquery.dataViewer, roles/logging.writer).
2. No pipeline, defina `GOOGLE_CLOUD_PROJECT` + `GOOGLE_CLOUD_LOCATION` para usar o endpoint **Vertex AI** (mesma chamada, endpoint `aiplatform.googleapis.com`).
3. `looker/INSTRUCOES-LOOKER.md` conecta o Looker Studio ao Cloud SQL/BigQuery e monta os 3 dashboards.

## ☁️ Estado GCP (25/12/2026)
- **Projeto:** `gcp-saude-demo-fell` (conta fell369srv@gmail.com)
- **BigQuery (dataset `saude_demo`, sandbox grátis):** tabelas `pacientes` (4), `atendimentos` (4), `extracoes_clinicas` (15) carregadas do pipeline real — consultáveis via `bq query --use_legacy_sql=false "SELECT ... FROM \`gcp-saude-demo-fell.saude_demo.extracoes_clinicas\`"`
- **Cloud SQL:** pendente — a conta de faturamento está fechada (`open: false`); a instância está pronta no Terraform e o pipeline roda sem mudança no Postgres local (mesma engine).
- **Looker Studio:** conectar ao BigQuery → `saude_demo` → montar os 3 painéis (passo a passo em `looker/INSTRUCOES-LOOKER.md`).
