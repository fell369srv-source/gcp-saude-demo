#!/usr/bin/env python3
"""Exporta os atendimentos como calendário iCalendar (.ics) — integração que roda sem OAuth.

Cada atendimento vira um VEVENT de dia inteiro ("Visita — {paciente}") com UID determinístico.
O script OAuth de verdade (Google Calendar API) fica em workspace/calendar_demo.js.
"""
import datetime as dt
import os
import pathlib
import sys

import psycopg2
from dotenv import load_dotenv

load_dotenv()


def _escapar(texto: str) -> str:
    """Escapa texto conforme RFC 5545 (\\\\ ; , e quebra de linha)."""
    return (texto.replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def montar_ics(atendimentos: list[dict]) -> str:
    """Função pura: lista de atendimentos -> texto .ics (CRLF)."""
    linhas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//gcp-saude-demo//PT-BR",
              "CALSCALE:GREGORIAN"]
    for a in atendimentos:
        dia = str(a["data"]).replace("-", "")
        inicio = dt.date.fromisoformat(str(a["data"]))
        fim = inicio + dt.timedelta(days=1)
        linhas += [
            "BEGIN:VEVENT",
            f"UID:atendimento-{a['id']}@gcp-saude-demo",
            f"DTSTAMP:{dt.datetime.now(dt.UTC):%Y%m%dT%H%M%SZ}",
            f"DTSTART;VALUE=DATE:{dia}",
            f"DTEND;VALUE=DATE:{fim:%Y%m%d}",
            f"SUMMARY:{_escapar('Visita — ' + str(a['paciente']))}",
            f"DESCRIPTION:{_escapar(str(a.get('tipo') or 'atendimento'))}",
            "END:VEVENT",
        ]
    linhas.append("END:VCALENDAR")
    return "\r\n".join(linhas) + "\r\n"


def main(saida: str = "calendar/atendimentos.ics") -> int:
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    cur = conn.cursor()
    cur.execute(
        "SELECT a.id, p.nome_ficticio AS paciente, a.data::text AS data, a.tipo "
        "FROM atendimentos a JOIN pacientes p ON p.id = a.paciente_id ORDER BY a.data, a.id")
    atendimentos = [dict(zip(("id", "paciente", "data", "tipo"), r)) for r in cur.fetchall()]
    cur.close()
    conn.close()
    dest = pathlib.Path(saida)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(montar_ics(atendimentos).encode("utf-8"))
    print(f"ics: {len(atendimentos)} eventos -> {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "calendar/atendimentos.ics"))
