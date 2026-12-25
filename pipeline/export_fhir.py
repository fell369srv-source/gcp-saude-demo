#!/usr/bin/env python3
"""Exporta as extrações clínicas como Bundle FHIR R4 — interoperabilidade para sistemas de saúde.

Mapeamento (alinhado ao mapeamento do Domus — RNDS/SUS são R4 4.0.1):
  pacientes           -> Patient
  atendimentos        -> Encounter (home health, finished)
  extracoes_clinicas  -> Condition (severity <- gravidade; note <- trecho_fonte; extension <- confianca)
  Bundle              -> type=collection, validação estrutural com fhir.resources (R4B; compatível com R4/RNDS nos recursos usados)

Recursos marcados com meta.tag "synthetic-data" — os dados do lab são 100% sintéticos.
"""
import datetime as dt
import json
import os
import pathlib
import re
import sys
import uuid

import psycopg2
from dotenv import load_dotenv
from fhir.resources.R4B.bundle import (
    Bundle,  # R4B (4.3.0) — compatível com R4 nos recursos usados
)

load_dotenv()

NS_UUID = uuid.UUID("6a1f7c7e-1f5a-4c4b-9a43-6b5c3a1e0d10")  # namespace estável p/ fullUrl determinístico
EXT_CONFIANCA = "https://gcp-saude-demo.example/fhir/StructureDefinition/confianca-extracao"
TAG_SINTETICO = {"system": "https://gcp-saude-demo.example/fhir/tags", "code": "synthetic-data"}

GRAVIDADE_FHIR = {
    "leve": ("mild", "leve"),
    "moderada": ("moderate", "moderada"),
    "grave": ("severe", "grave"),
}
CID10_RE = re.compile(r"^[A-Z]\d{2}(\.\d{1,2})?$")


def _full_url(tipo: str, ident) -> str:
    return "urn:uuid:" + str(uuid.uuid5(NS_UUID, f"{tipo}/{ident}"))


def _patient(p: dict) -> dict:
    return {
        "resourceType": "Patient",
        "id": str(p["id"]),
        "meta": {"tag": [TAG_SINTETICO]},
        "name": [{"text": p["nome_ficticio"], "use": "usual"}],
    }


def _encounter(a: dict) -> dict:
    return {
        "resourceType": "Encounter",
        "id": str(a["id"]),
        "meta": {"tag": [TAG_SINTETICO]},
        "status": "finished",
        "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                  "code": "HH", "display": "home health"},
        "type": [{"text": a["tipo"]}] if a.get("tipo") else [],
        "subject": {"reference": f"Patient/{a['paciente_id']}"},
        "period": {"start": a["data"]},
    }


def _condition(e: dict) -> dict:
    codigo = {"text": e["condicao"]}
    cid = (e.get("cid10_sugerido") or "").strip().upper()
    if CID10_RE.match(cid):
        codigo["coding"] = [{"system": "http://hl7.org/fhir/sid/icd-10", "code": cid, "display": e["condicao"]}]
    sev_code, sev_display = GRAVIDADE_FHIR.get(e.get("gravidade") or "", (None, None))
    cond = {
        "resourceType": "Condition",
        "id": str(e["id"]),
        "meta": {"tag": [TAG_SINTETICO]},
        "clinicalStatus": {
            "coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}]},
        "verificationStatus": {
            "coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status",
                        "code": "unconfirmed"}]},
        "code": codigo,
        "subject": {"reference": f"Patient/{e['paciente_id']}"},
        "encounter": {"reference": f"Encounter/{e['atendimento_id']}"},
    }
    if sev_code:
        cond["severity"] = {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-severity",
                                        "code": sev_code, "display": sev_display}]}
    if e.get("trecho_fonte"):
        cond["note"] = [{"text": f"Trecho-fonte: {e['trecho_fonte']}"}]
    if e.get("confianca") is not None:
        cond["extension"] = [{"url": EXT_CONFIANCA, "valueDecimal": float(e["confianca"])}]
    return cond


def montar_bundle(pacientes: list[dict], atendimentos: list[dict], extracoes: list[dict]) -> dict:
    """Monta o Bundle (dict) a partir das linhas das 3 tabelas — função pura, testável."""
    entradas = []
    for p in pacientes:
        entradas.append({"fullUrl": _full_url("Patient", p["id"]), "resource": _patient(p)})
    for a in atendimentos:
        entradas.append({"fullUrl": _full_url("Encounter", a["id"]), "resource": _encounter(a)})
    for e in extracoes:
        entradas.append({"fullUrl": _full_url("Condition", e["id"]), "resource": _condition(e)})
    bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "timestamp": dt.datetime.now(dt.UTC).isoformat(),
        "total": len(entradas),
        "entry": entradas,
    }
    # validação estrutural com os modelos oficiais FHIR R4 (fhir.resources)
    Bundle.model_validate(bundle)
    return bundle


def main(saida: str = "fhir/bundle-saude-demo.json") -> int:
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    cur = conn.cursor()
    cur.execute("SELECT id, nome_ficticio, idade, plano FROM pacientes ORDER BY id")
    pacientes = [dict(zip(("id", "nome_ficticio", "idade", "plano"), r)) for r in cur.fetchall()]
    cur.execute("SELECT id, paciente_id, data::text, tipo FROM atendimentos ORDER BY id")
    atendimentos = [dict(zip(("id", "paciente_id", "data", "tipo"), r)) for r in cur.fetchall()]
    cur.execute("SELECT id, atendimento_id, condicao, cid10_sugerido, gravidade, trecho_fonte, confianca "
                "FROM extracoes_clinicas ORDER BY id")
    extracoes = [dict(zip(("id", "atendimento_id", "condicao", "cid10_sugerido", "gravidade",
                           "trecho_fonte", "confianca"), r)) for r in cur.fetchall()]
    cur.close()
    conn.close()
    mapa_paciente = {a["id"]: a["paciente_id"] for a in atendimentos}
    for e in extracoes:
        e["paciente_id"] = mapa_paciente.get(e["atendimento_id"])
    bundle = montar_bundle(pacientes, atendimentos, extracoes)
    dest = pathlib.Path(saida)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(bundle, ensure_ascii=False, indent=2))
    print(json.dumps({"evento": "fhir_export", "destino": str(dest), "recursos": bundle["total"],
                      "pacientes": len(pacientes), "encontros": len(atendimentos),
                      "condicoes": len(extracoes)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "fhir/bundle-saude-demo.json"))
