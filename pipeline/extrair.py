#!/usr/bin/env python3
"""Extrai condições clínicas de relatórios não estruturados -> JSON validado -> Cloud SQL/Postgres."""
import json, os, sys, pathlib, datetime
import psycopg2
from dotenv import load_dotenv
from google import genai

load_dotenv()
SCHEMA = {
    "condicoes": [{
        "condicao": "string", "cid10_sugerido": "string|null",
        "gravidade": "leve|moderada|grave", "trecho_fonte": "string",
        "confianca": "float 0-1"
    }]
}
PROMPT = (
    "Você é um assistente clínico. Extraia do relatório de atendimento abaixo todas as condições "
    "de saúde mencionadas. Responda APENAS com JSON válido no schema: "
    + json.dumps(SCHEMA, ensure_ascii=False)
    + ". O campo trecho_fonte deve citar o trecho EXATO do relatório que fundamenta a condição. "
    + "Em caso de dúvida, use confiança menor. Relatório:\n\n"
)

def cliente():
    from google import genai
    return genai.Client(api_key=os.environ["GEMINI_API_KEY"])

def extrair(relatorio: str):
    """Extrai condições clínicas -> JSON estruturado. Dois backends:
    - GEMINI_API_KEY: SDK google-genai (Gemini API / Vertex AI, mesmo contrato)
    - USE_AGY=1: assinatura Google AI Pro via CLI Antigravity (mesmo modelo Gemini)
    """
    prompt = PROMPT + relatorio
    if os.environ.get("GEMINI_API_KEY"):
        resp = cliente().models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        return json.loads(resp.text)
    import subprocess as sp
    out = sp.run(["agy", "--print", prompt], capture_output=True, text=True, timeout=420)
    txt = (out.stdout or "") + (out.stderr or "")
    depth, start = 0, None
    for j, ch in enumerate(txt):
        if ch == "{":
            if depth == 0: start = j
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                return json.loads(txt[start:j+1])
    raise ValueError("sem JSON na saída: " + txt[:200])

def main(pasta):
    arqs = sorted(pathlib.Path(pasta).glob("*.txt"))
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    cur = conn.cursor()
    for arq in arqs:
        texto = arq.read_text(encoding="utf-8")
        # metadados sintéticos nas 3 primeiras linhas: nome|idade|plano|data|tipo
        meta, relatorio = texto.split("\n", 1)[0].split("|"), "\n".join(texto.split("\n")[1:])
        nome, idade, plano, data, tipo = [m.strip() for m in meta]
        cur.execute("INSERT INTO pacientes (nome_ficticio, idade, plano) VALUES (%s,%s,%s) RETURNING id",
                    (nome, int(idade), plano))
        pid = cur.fetchone()[0]
        cur.execute("INSERT INTO atendimentos (paciente_id, data, tipo, relatorio_txt) VALUES (%s,%s,%s,%s) RETURNING id",
                    (pid, data, tipo, relatorio))
        aid = cur.fetchone()[0]
        resultado = extrair(relatorio)
        for c in resultado.get("condicoes", []):
            cur.execute(
                "INSERT INTO extracoes_clinicas (atendimento_id, condicao, cid10_sugerido, gravidade, trecho_fonte, confianca, modelo) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                (aid, c["condicao"], c.get("cid10_sugerido"), c["gravidade"], c["trecho_fonte"],
                 float(c["confianca"]), "gemini-2.5-flash"))
        print(f"[ok] {arq.name}: {len(resultado.get('condicoes', []))} condições extraídas")
        # observabilidade estruturada (equivalente Cloud Logging)
        print(json.dumps({"evento": "extracao", "arquivo": arq.name,
                          "ts": datetime.datetime.now().isoformat()}, ensure_ascii=False))
    conn.commit(); cur.close(); conn.close()

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dados/relatorios-sinteticos")
