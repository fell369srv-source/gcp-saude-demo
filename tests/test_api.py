"""Testes da API REST (TestClient + consulta mockada — sem banco)."""
import pathlib
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pipeline"))

import api

client = TestClient(api.app)

PACIENTE = {"id": 1, "nome_ficticio": "Joana (sintética)", "idade": 78, "plano": "particular"}


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_kpis(monkeypatch):
    def fake_consulta(sql, params=()):
        if "GROUP BY data" in sql:
            return [{"data": "2026-12-01", "atendimentos": 2}]
        if "GROUP BY condicao" in sql:
            return [{"condicao": "Febre", "n": 1, "confianca_media": 0.9}]
        return [{"modelo": "gemini-2.5-flash", "n": 16, "confianca_media": 0.91,
                 "latencia_media_ms": 32000}]

    monkeypatch.setattr(api, "consulta", fake_consulta)
    body = client.get("/kpis").json()
    assert body["operacional"][0]["data"] == "2026-12-01"
    assert body["clinico"][0]["condicao"] == "Febre"
    assert body["tecnico"][0]["latencia_media_ms"] == 32000


def test_pacientes(monkeypatch):
    monkeypatch.setattr(api, "consulta", lambda sql, params=(): [PACIENTE])
    assert client.get("/pacientes").json()[0]["nome_ficticio"] == "Joana (sintética)"


def test_extracoes_paciente_404(monkeypatch):
    monkeypatch.setattr(api, "consulta", lambda sql, params=(): [])
    assert client.get("/pacientes/999/extracoes").status_code == 404


def test_fhir_bundle(monkeypatch):
    def fake_consulta(sql, params=()):
        if "FROM pacientes" in sql:
            return [PACIENTE]
        if "FROM atendimentos" in sql:
            return [{"id": 2, "paciente_id": 1, "data": "2026-12-01", "tipo": "visita_domiciliar"}]
        return [{"id": 10, "atendimento_id": 2, "paciente_id": 1, "condicao": "Febre",
                 "cid10_sugerido": None, "gravidade": "leve",
                 "trecho_fonte": "Temperatura 37,8C", "confianca": 0.9}]

    monkeypatch.setattr(api, "consulta", fake_consulta)
    body = client.get("/fhir/bundle").json()
    assert body["resourceType"] == "Bundle" and body["total"] == 3


def test_ingest_texto_invalido_422():
    r = client.post("/ingest", json={"arquivo": "x.txt", "texto": "sem metadados"})
    assert r.status_code == 422
