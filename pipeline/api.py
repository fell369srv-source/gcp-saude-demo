#!/usr/bin/env python3
"""API REST (FastAPI) sobre o lab de dados de saúde.

Endpoints:
  GET  /health                        -> status
  GET  /kpis                          -> agregados operacional / clínico / técnico
  GET  /pacientes                     -> lista de pacientes
  GET  /pacientes/{id}/extracoes      -> condições extraídas do paciente
  GET  /fhir/bundle                   -> Bundle FHIR R4B (validado com fhir.resources)
  POST /ingest                        -> ingere um relatório (texto completo) e devolve a extração

Uso: uvicorn pipeline.api:app --reload   (docs em http://localhost:8000/docs)
"""
import os

import psycopg2
from fastapi import FastAPI, HTTPException
from psycopg2.extras import RealDictCursor
from pydantic import BaseModel

try:  # rodando como pacote (uvicorn pipeline.api:app)
    from . import export_fhir, extrair
except ImportError:  # rodando de dentro de pipeline/ (testes)
    import export_fhir
    import extrair

app = FastAPI(
    title="gcp-saude-demo API",
    description="API REST do laboratório de dados de saúde: extrações clínicas + FHIR",
    version="1.0.0",
)


def consulta(sql: str, params: tuple = ()) -> list[dict]:
    """Executa um SELECT e devolve linhas como dicts (monkeypatch nos testes)."""
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/kpis")
def kpis() -> dict:
    operacionais = consulta(
        "SELECT data::text AS data, count(*) AS atendimentos "
        "FROM atendimentos GROUP BY data ORDER BY data")
    clinicos = consulta(
        "SELECT condicao, count(*) AS n, round(avg(confianca)::numeric, 2) AS confianca_media "
        "FROM extracoes_clinicas GROUP BY condicao ORDER BY n DESC, confianca_media DESC")
    tecnicos = consulta(
        "SELECT modelo, count(*) AS n, round(avg(confianca)::numeric, 2) AS confianca_media, "
        "round(avg(latencia_ms))::int AS latencia_media_ms "
        "FROM extracoes_clinicas GROUP BY modelo")
    return {"operacional": operacionais, "clinico": clinicos, "tecnico": tecnicos}


@app.get("/pacientes")
def pacientes() -> list[dict]:
    return consulta("SELECT id, nome_ficticio, idade, plano FROM pacientes ORDER BY id")


@app.get("/pacientes/{paciente_id}/extracoes")
def extracoes_do_paciente(paciente_id: int) -> list[dict]:
    linhas = consulta(
        "SELECT e.id, a.data::text AS data, e.condicao, e.cid10_sugerido, e.gravidade, "
        "e.trecho_fonte, e.confianca, e.modelo "
        "FROM extracoes_clinicas e JOIN atendimentos a ON a.id = e.atendimento_id "
        "WHERE a.paciente_id = %s ORDER BY e.id", (paciente_id,))
    if not linhas:
        existe = consulta("SELECT 1 AS ok FROM pacientes WHERE id = %s", (paciente_id,))
        if not existe:
            raise HTTPException(status_code=404, detail="paciente não encontrado")
    return linhas


@app.get("/fhir/bundle")
def fhir_bundle() -> dict:
    pac = consulta("SELECT id, nome_ficticio, idade, plano FROM pacientes ORDER BY id")
    atd = consulta("SELECT id, paciente_id, data::text AS data, tipo FROM atendimentos ORDER BY id")
    ex = consulta(
        "SELECT e.id, e.atendimento_id, a.paciente_id, e.condicao, e.cid10_sugerido, "
        "e.gravidade, e.trecho_fonte, e.confianca "
        "FROM extracoes_clinicas e JOIN atendimentos a ON a.id = e.atendimento_id ORDER BY e.id")
    return export_fhir.montar_bundle(pac, atd, ex)


class IngestBody(BaseModel):
    arquivo: str
    texto: str  # 1ª linha = nome|idade|plano|data|tipo ; resto = relatório


@app.post("/ingest")
def ingest(body: IngestBody) -> dict:
    try:
        nome, idade, plano, data, tipo, relatorio = extrair.parse_relatorio(body.texto)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"texto inválido: {exc}") from exc
    resultado, latencia_ms, custo_usd = extrair.extrair(relatorio)
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        cur = conn.cursor()
        aid = extrair.upsert_atendimento(cur, arquivo=body.arquivo, nome=nome, idade=idade,
                                         plano=plano, data=data, tipo=tipo, relatorio=relatorio)
        for c in resultado.condicoes:
            cur.execute(
                "INSERT INTO extracoes_clinicas (atendimento_id, condicao, cid10_sugerido, gravidade, "
                "trecho_fonte, confianca, modelo, latencia_ms, custo_usd) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (aid, c.condicao, c.cid10_sugerido, c.gravidade, c.trecho_fonte,
                 float(c.confianca), extrair.MODELO, latencia_ms, custo_usd))
        conn.commit()
        cur.close()
    finally:
        conn.close()
    return {"atendimento_id": aid, "condicoes": len(resultado.condicoes),
            "latencia_ms": latencia_ms, "custo_usd": custo_usd}
