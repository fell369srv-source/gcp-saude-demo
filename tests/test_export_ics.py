"""Testes do export iCalendar (RFC 5545)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pipeline"))

import export_ics as ics

ATENDIMENTOS = [
    {"id": 2, "paciente": "Joana (sintética)", "data": "2026-12-01", "tipo": "visita_domiciliar"},
    {"id": 3, "paciente": "Mario, teste; sintético", "data": "2026-12-02", "tipo": "telemonitoramento"},
]


def test_gera_ics_valido():
    txt = ics.montar_ics(ATENDIMENTOS)
    assert txt.startswith("BEGIN:VCALENDAR") and txt.rstrip().endswith("END:VCALENDAR")
    assert txt.count("BEGIN:VEVENT") == 2 and txt.count("END:VEVENT") == 2
    assert "UID:atendimento-2@gcp-saude-demo" in txt
    assert "DTSTART;VALUE=DATE:20261201" in txt
    assert "DTEND;VALUE=DATE:20261202" in txt


def test_linhas_crlf():
    txt = ics.montar_ics(ATENDIMENTOS)
    assert "\r\n" in txt


def test_escapamento_rfc5545():
    txt = ics.montar_ics(ATENDIMENTOS)
    assert "Mario\\, teste\\; sintético" in txt
