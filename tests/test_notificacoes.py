"""Testes do adapter de notificação (dry-run)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "pipeline"))

import notificacoes as nt


def test_dry_run_nao_envia():
    r = nt.DryRunNotificador().enviar("+5511999999999", "oi")
    assert r["status"] == "dry_run" and r["adapter"] == "dry-run"


def test_mensagem_visita():
    assert nt.mensagem_visita("Joana", "2026-12-01", "visita_domiciliar") == (
        "Lembrete: visita domiciliar de Joana em 2026-12-01.")


def test_notificar_atendimentos_um_por_visita():
    atds = [{"paciente": "Joana", "data": "2026-12-01", "tipo": "visita_domiciliar"},
            {"paciente": "Mario", "data": "2026-12-02", "tipo": "telemonitoramento"}]
    out = nt.notificar_atendimentos(atds, nt.DryRunNotificador(), telefone="+5511999999999")
    assert len(out) == 2 and all(x["status"] == "dry_run" for x in out)
