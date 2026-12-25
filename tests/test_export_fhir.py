"""Testes do export FHIR R4 (Bundle validado com fhir.resources)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pipeline"))

import export_fhir as fx

PACIENTES = [{"id": 1, "nome_ficticio": "Joana (sintética)", "idade": 78, "plano": "particular"}]
ATENDIMENTOS = [{"id": 2, "paciente_id": 1, "data": "2026-12-01", "tipo": "visita_domiciliar"}]
EXTRACOES = [{
    "id": 10, "atendimento_id": 2, "paciente_id": 1, "condicao": "Hipertensão arterial",
    "cid10_sugerido": "I10", "gravidade": "moderada",
    "trecho_fonte": "Uso irregular da medicação para hipertensão", "confianca": 0.85,
}]


def test_montar_bundle_valida_estrutura():
    b = fx.montar_bundle(PACIENTES, ATENDIMENTOS, EXTRACOES)
    assert b["resourceType"] == "Bundle" and b["total"] == 3
    tipos = [e["resource"]["resourceType"] for e in b["entry"]]
    assert tipos == ["Patient", "Encounter", "Condition"]


def test_condition_mapeia_severidade_cid_e_extensao():
    b = fx.montar_bundle([], [], EXTRACOES)
    cond = b["entry"][0]["resource"]
    assert cond["severity"]["coding"][0]["code"] == "moderate"
    assert cond["code"]["coding"][0]["code"] == "I10"
    assert cond["extension"][0]["valueDecimal"] == 0.85
    assert "Trecho-fonte:" in cond["note"][0]["text"]
    assert cond["subject"]["reference"] == "Patient/1"
    assert cond["encounter"]["reference"] == "Encounter/2"


def test_cid_invalido_nao_vira_coding():
    e = dict(EXTRACOES[0], cid10_sugerido="texto livre qualquer")
    b = fx.montar_bundle([], [], [e])
    assert "coding" not in b["entry"][0]["resource"]["code"]


def test_recursos_marcados_como_sinteticos():
    b = fx.montar_bundle(PACIENTES, ATENDIMENTOS, EXTRACOES)
    for e in b["entry"]:
        tags = [t["code"] for t in e["resource"]["meta"]["tag"]]
        assert "synthetic-data" in tags
