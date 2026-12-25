#!/usr/bin/env python3
"""KPIs que alimentam os dashboards do Looker Studio (op., clínico, técnico)."""
import os, psycopg2
from dotenv import load_dotenv
load_dotenv()
conn = psycopg2.connect(os.environ["DATABASE_URL"]); cur = conn.cursor()

print("== OPERACIONAIS ==")
cur.execute("SELECT data, count(*) FROM atendimentos GROUP BY data ORDER BY data")
for d, n in cur.fetchall(): print(f"atendimentos {d}: {n}")

print("\n== CLÍNICOS ==")
cur.execute("SELECT condicao, count(*), round(avg(confianca)::numeric,2) FROM extracoes_clinicas GROUP BY condicao ORDER BY 2 DESC")
for c, n, conf in cur.fetchall(): print(f"{c}: {n} extrações (confiança média {conf})")

print("\n== TÉCNICOS ==")
cur.execute("SELECT modelo, count(*), round(avg(confianca)::numeric,2) FROM extracoes_clinicas GROUP BY modelo")
for m, n, conf in cur.fetchall(): print(f"{m}: {n} extrações, confiança média {conf}")
cur.close(); conn.close()
