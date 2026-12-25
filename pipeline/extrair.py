#!/usr/bin/env python3
"""Extração de dados clínicos: relatórios não estruturados -> JSON validado (pydantic) -> PostgreSQL/Cloud SQL.

Backends (o primeiro configurado vale):
  USE_AGY=1             -> CLI Antigravity (assinatura Google AI Pro; mesmo modelo Gemini)
  GOOGLE_CLOUD_PROJECT  -> google-genai SDK em modo Vertex AI (vertexai=True, project, location)
  GEMINI_API_KEY        -> google-genai SDK (Gemini API)

Garantias:
  * validação de esquema com pydantic (gravidade, confiança em [0,1], campos obrigatórios)
  * retry com backoff (3 tentativas) e quarentena do JSON inválido em log/quarantine/
  * idempotência: chave natural = nome do arquivo (atendimentos.arquivo UNIQUE) —
    reprocessar substitui as extrações do arquivo e nunca duplica
  * observabilidade: log estruturado (JSON por linha) + latência e custo por extração
"""
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import time
from typing import Literal

import psycopg2
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()

MODELO = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
MAX_TENTATIVAS = 3
QUARENTENA = pathlib.Path(__file__).resolve().parent.parent / "log" / "quarantine"

# Preço público aproximado do gemini-2.5-flash (US$ / 1M tokens) — só para estimativa de custo
PRECO_INPUT_MILHAO = 0.30
PRECO_OUTPUT_MILHAO = 2.50


class Condicao(BaseModel):
    condicao: str = Field(min_length=2)
    cid10_sugerido: str | None = None
    gravidade: Literal["leve", "moderada", "grave"]
    trecho_fonte: str = Field(min_length=5)
    confianca: float = Field(ge=0.0, le=1.0)


class Extracao(BaseModel):
    condicoes: list[Condicao]


ESQUEMA_PROMPT = {
    "condicoes": [{
        "condicao": "string",
        "cid10_sugerido": "string|null",
        "gravidade": "leve|moderada|grave",
        "trecho_fonte": "string (citação EXATA do relatório)",
        "confianca": "float 0-1",
    }]
}

PROMPT = (
    "Você é um assistente clínico. Extraia do relatório de atendimento abaixo todas as condições "
    "de saúde mencionadas. Responda APENAS com JSON válido no schema: "
    + json.dumps(ESQUEMA_PROMPT, ensure_ascii=False)
    + ". O campo trecho_fonte deve citar o trecho EXATO do relatório que fundamenta a condição. "
    + "Em caso de dúvida, use confiança menor. Relatório:\n\n"
)


def extrair_json_da_saida(texto: str) -> dict:
    """Devolve o primeiro objeto JSON balanceado encontrado no texto (tolerante a ruído)."""
    profundidade = 0
    inicio = None
    for i, ch in enumerate(texto):
        if ch == "{":
            if profundidade == 0:
                inicio = i
            profundidade += 1
        elif ch == "}":
            profundidade -= 1
            if profundidade == 0 and inicio is not None:
                try:
                    return json.loads(texto[inicio:i + 1])
                except json.JSONDecodeError:
                    inicio = None
    raise ValueError("nenhum JSON válido encontrado na saída do modelo")


def estimar_custo(resp) -> float | None:
    """Custo estimado em USD a partir do usage_metadata (quando disponível)."""
    try:
        um = resp.usage_metadata
        tokens_in = int(getattr(um, "prompt_token_count", 0) or 0)
        tokens_out = int((getattr(um, "candidates_token_count", 0) or 0)
                         + (getattr(um, "thoughts_token_count", 0) or 0))
        return round(tokens_in * PRECO_INPUT_MILHAO / 1e6 + tokens_out * PRECO_OUTPUT_MILHAO / 1e6, 6)
    except Exception:  # noqa: BLE001 — qualquer falha aqui vira "custo desconhecido"
        return None


def chamar_modelo(prompt: str) -> tuple[str, int, float | None]:
    """Chama o backend configurado. Devolve (texto, latencia_ms, custo_usd|None)."""
    t0 = time.monotonic()
    if os.environ.get("USE_AGY") == "1":
        out = subprocess.run(["agy", "--print", prompt], check=False, capture_output=True, text=True, timeout=420)
        texto, custo = (out.stdout or "") + (out.stderr or ""), None
    else:
        from google import genai
        if os.environ.get("GOOGLE_CLOUD_PROJECT"):
            client = genai.Client(
                vertexai=True,
                project=os.environ["GOOGLE_CLOUD_PROJECT"],
                location=os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1"),
            )
        else:
            client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        resp = client.models.generate_content(
            model=MODELO, contents=prompt,
            config={"response_mime_type": "application/json"})
        texto, custo = resp.text or "", estimar_custo(resp)
    return texto, int((time.monotonic() - t0) * 1000), custo


def extrair(relatorio: str) -> tuple[Extracao, int, float | None]:
    """Extrai e valida, com retry e backoff. Devolve (Extracao válida, latencia_ms, custo_usd)."""
    ultimo_erro: Exception | None = None
    for tentativa in range(1, MAX_TENTATIVAS + 1):
        try:
            texto, latencia_ms, custo = chamar_modelo(PROMPT + relatorio)
            return Extracao.model_validate(extrair_json_da_saida(texto)), latencia_ms, custo
        except Exception as e:  # noqa: BLE001 — vale para JSON inválido, schema e timeout
            ultimo_erro = e
            if tentativa < MAX_TENTATIVAS:
                time.sleep(2 * tentativa)
    raise RuntimeError(f"falhou após {MAX_TENTATIVAS} tentativas: {ultimo_erro}")


def quarentenar(arquivo: str, erro: Exception) -> pathlib.Path:
    QUARENTENA.mkdir(parents=True, exist_ok=True)
    destino = QUARENTENA / f"{pathlib.Path(arquivo).stem}-{dt.datetime.now():%Y%m%d-%H%M%S}.json"
    destino.write_text(json.dumps({
        "arquivo": arquivo, "erro": str(erro), "ts": dt.datetime.now().isoformat()}, ensure_ascii=False))
    return destino


def parse_relatorio(texto: str) -> tuple[str, int, str, str, str, str]:
    """1ª linha = metadados sintéticos: nome|idade|plano|data|tipo; resto = relatório."""
    primeira, _, corpo = texto.partition("\n")
    nome, idade, plano, data, tipo = [m.strip() for m in primeira.split("|")]
    return nome, int(idade), plano, data, tipo, corpo.strip()


def upsert_atendimento(cur, *, arquivo, nome, idade, plano, data, tipo, relatorio) -> int:
    """Idempotente: paciente por nome; atendimento por arquivo (UNIQUE); extrações são substituídas."""
    cur.execute("SELECT id FROM pacientes WHERE nome_ficticio = %s", (nome,))
    linha = cur.fetchone()
    if linha:
        paciente_id = linha[0]
        cur.execute("UPDATE pacientes SET idade=%s, plano=%s WHERE id=%s", (int(idade), plano, paciente_id))
    else:
        cur.execute("INSERT INTO pacientes (nome_ficticio, idade, plano) VALUES (%s,%s,%s) RETURNING id",
                    (nome, int(idade), plano))
        paciente_id = cur.fetchone()[0]
    cur.execute(
        """INSERT INTO atendimentos (paciente_id, data, tipo, relatorio_txt, arquivo)
           VALUES (%s,%s,%s,%s,%s)
           ON CONFLICT (arquivo) DO UPDATE
             SET paciente_id = EXCLUDED.paciente_id, data = EXCLUDED.data,
                 tipo = EXCLUDED.tipo, relatorio_txt = EXCLUDED.relatorio_txt
           RETURNING id""",
        (paciente_id, data, tipo, relatorio, arquivo))
    atendimento_id = cur.fetchone()[0]
    cur.execute("DELETE FROM extracoes_clinicas WHERE atendimento_id = %s", (atendimento_id,))
    return atendimento_id


def main(pasta: str) -> int:
    arqs = sorted(pathlib.Path(pasta).glob("*.txt"))
    if not arqs:
        print(json.dumps({"evento": "erro", "motivo": "nenhum .txt encontrado", "pasta": pasta}))
        return 1
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    cur = conn.cursor()
    falhas = 0
    for arq in arqs:
        nome, idade, plano, data, tipo, relatorio = parse_relatorio(arq.read_text(encoding="utf-8"))
        try:
            resultado, latencia_ms, custo_usd = extrair(relatorio)
        except Exception as e:  # noqa: BLE001 — registra, quarentena e segue
            falhas += 1
            q = quarentenar(str(arq), e)
            print(json.dumps({"evento": "falha", "arquivo": arq.name, "erro": str(e)[:200],
                              "quarentena": str(q)}, ensure_ascii=False))
            continue
        aid = upsert_atendimento(cur, arquivo=arq.name, nome=nome, idade=idade, plano=plano,
                                 data=data, tipo=tipo, relatorio=relatorio)
        for c in resultado.condicoes:
            cur.execute(
                "INSERT INTO extracoes_clinicas (atendimento_id, condicao, cid10_sugerido, gravidade, "
                "trecho_fonte, confianca, modelo, latencia_ms, custo_usd) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (aid, c.condicao, c.cid10_sugerido, c.gravidade, c.trecho_fonte,
                 float(c.confianca), MODELO, latencia_ms, custo_usd))
        conn.commit()
        print(json.dumps({"evento": "extracao", "arquivo": arq.name,
                          "condicoes": len(resultado.condicoes), "latencia_ms": latencia_ms,
                          "custo_usd": custo_usd, "ts": dt.datetime.now().isoformat()},
                         ensure_ascii=False))
    cur.close()
    conn.close()
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "dados/relatorios-sinteticos"))
