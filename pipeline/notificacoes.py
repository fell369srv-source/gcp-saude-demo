#!/usr/bin/env python3
"""Notificação de agendamentos — adapter plugável (dry-run local + ZAPI/WhatsApp).

Nada é enviado por padrão: o adapter dry-run apenas registra o que seria enviado.
Para envio real via WhatsApp (ZAPI), defina ZAPI_INSTANCE_ID, ZAPI_TOKEN e ZAPI_PHONE.
"""
import json
import os
from typing import Protocol


class Notificador(Protocol):
    def enviar(self, destino: str, mensagem: str) -> dict: ...


class DryRunNotificador:
    """Adapter padrão: não envia nada — devolve o payload que seria enviado."""

    nome = "dry-run"

    def enviar(self, destino: str, mensagem: str) -> dict:
        payload = {"adapter": self.nome, "destino": destino, "mensagem": mensagem, "status": "dry_run"}
        print(json.dumps(payload, ensure_ascii=False))
        return payload


class ZapiNotificador:
    """Adapter WhatsApp via ZAPI (https://z-api.io) — requer credenciais no ambiente."""

    nome = "zapi"

    def __init__(self) -> None:
        self.instance = os.environ["ZAPI_INSTANCE_ID"]
        self.token = os.environ["ZAPI_TOKEN"]

    def enviar(self, destino: str, mensagem: str) -> dict:
        import httpx

        url = f"https://api.z-api.io/instances/{self.instance}/token/{self.token}/send-text"
        resp = httpx.post(url, json={"phone": destino, "message": mensagem}, timeout=15)
        return {"adapter": self.nome, "destino": destino, "status_code": resp.status_code}


def mensagem_visita(paciente: str, data: str, tipo: str) -> str:
    return f"Lembrete: {tipo.replace('_', ' ')} de {paciente} em {data}."


def notificar_atendimentos(atendimentos: list[dict], notificador: Notificador,
                           telefone: str | None = None) -> list[dict]:
    """Envia (ou simula) um lembrete por atendimento."""
    destino = telefone or os.environ.get("WHATSAPP_DESTINO", "+5500000000000")
    return [notificador.enviar(destino, mensagem_visita(a["paciente"], str(a["data"]), a.get("tipo") or "visita"))
            for a in atendimentos]
