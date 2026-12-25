#!/usr/bin/env python3
"""KPIs que alimentam os dashboards do Looker Studio (operacional, clínico, técnico)."""
import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()


def main() -> None:
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    cur = conn.cursor()

    print("== OPERACIONAIS ==")
    cur.execute("SELECT data, count(*) FROM atendimentos GROUP BY data ORDER BY data")
    for d, n in cur.fetchall():
        print(f"atendimentos {d}: {n}")

    print("\n== CLÍNICOS ==")
    cur.execute("SELECT condicao, count(*), round(avg(confianca)::numeric, 2) "
                "FROM extracoes_clinicas GROUP BY condicao ORDER BY 2 DESC, 3 DESC")
    for c, n, conf in cur.fetchall():
        print(f"{c}: {n} extrações (confiança média {conf})")

    print("\n== TÉCNICOS ==")
    cur.execute("SELECT modelo, count(*), round(avg(confianca)::numeric, 2), "
                "round(avg(latencia_ms))::int, round(avg(custo_usd)::numeric, 6) "
                "FROM extracoes_clinicas GROUP BY modelo")
    for m, n, conf, lat, custo in cur.fetchall():
        custo_txt = f"US$ {custo}" if custo is not None else "n/d (assinatura — sem custo por chamada)"
        print(f"{m}: {n} extrações, confiança média {conf}, latência média {lat} ms, custo médio {custo_txt}")

    cur.execute("SELECT sum(custo_usd) FROM extracoes_clinicas")
    total = cur.fetchone()[0]
    print(f"custo total estimado: {'US$ ' + str(total) if total is not None else 'n/d (modo assinatura)'}")
    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
