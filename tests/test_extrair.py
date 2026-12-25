"""Testes unitários do pipeline (sem banco — testam parsing, validação e custo)."""
import pathlib
import sys

import pytest
from pydantic import ValidationError

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pipeline"))

import extrair as ex


def test_extrai_json_de_saida_limpa():
    assert ex.extrair_json_da_saida('{"condicoes": []}') == {"condicoes": []}


def test_extrai_json_com_ruido_ao_redor():
    txt = 'bla bla ```json\n{"condicoes": [{"condicao": "Febre"}]}\n``` fim'
    assert ex.extrair_json_da_saida(txt)["condicoes"][0]["condicao"] == "Febre"


def test_sem_json_levanta_erro():
    with pytest.raises(ValueError):
        ex.extrair_json_da_saida("não tem objeto")


def test_validacao_aceita_payload_valido():
    payload = {"condicoes": [{"condicao": "Febre", "gravidade": "leve",
                               "trecho_fonte": "Temperatura 37,8C", "confianca": 0.85}]}
    e = ex.Extracao.model_validate(payload)
    assert e.condicoes[0].gravidade == "leve"


@pytest.mark.parametrize("ruim", [
    {"condicao": "X", "gravidade": "leve", "trecho_fonte": "curto", "confianca": 0.9},
    {"condicao": "Febre", "gravidade": "extrema", "trecho_fonte": "trecho ok", "confianca": 0.9},
    {"condicao": "Febre", "gravidade": "leve", "trecho_fonte": "trecho ok", "confianca": 1.5},
    {"condicao": "Febre", "gravidade": "leve", "trecho_fonte": "trecho ok"},
])
def test_validacao_rejeita(ruim):
    with pytest.raises(ValidationError):
        ex.Extracao.model_validate({"condicoes": [ruim]})


def test_parse_relatorio():
    texto = "Joana (sintética)|78|particular|2026-12-01|visita_domiciliar\nPaciente refere quedas."
    nome, idade, plano, data, tipo, rel = ex.parse_relatorio(texto)
    assert (nome, idade, plano, data, tipo) == (
        "Joana (sintética)", 78, "particular", "2026-12-01", "visita_domiciliar")
    assert rel == "Paciente refere quedas."


class _Usage:
    prompt_token_count = 1000
    candidates_token_count = 500
    thoughts_token_count = 0


class _Resp:
    usage_metadata = _Usage()


def test_estimar_custo():
    c = ex.estimar_custo(_Resp())
    assert abs(c - (1000 * 0.30 / 1e6 + 500 * 2.50 / 1e6)) < 1e-9


def test_estimar_custo_sem_uso_devolve_none():
    class _R:
        pass

    assert ex.estimar_custo(_R()) is None
