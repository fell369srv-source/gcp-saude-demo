#!/usr/bin/env python3
"""Gera relatórios clínicos sintéticos determinísticos (seed fixa) para demonstrar escala.

Uso: python dados/gerar_sinteticos.py [n] [pasta_destino]
Formato igual ao dos relatórios manuais: 1ª linha = nome|idade|plano|data|tipo
"""
import pathlib
import random
import sys

FRASES = [
    "Hipertensão arterial sistêmica com uso irregular da medicação.",
    "Diabetes mellitus tipo 2; glicemia capilar 210 mg/dL.",
    "Quedas frequentes nos últimos meses e dor articular em joelhos.",
    "Úlcera por pressão sacral grau 2 em paciente acamado.",
    "Febre de 38,2 °C e tosse produtiva há 3 dias.",
    "Dispneia aos esforços e edema em membros inferiores.",
    "Disfagia a sólidos com risco de broncoaspiração.",
    "Baixa adesão ao tratamento medicamentoso.",
    "Hipoxemia com saturação de 91% em ar ambiente.",
    "Oligúria nas últimas 24 horas.",
    "Ferida operatória com sinais flogísticos e secreção.",
    "Tontura ao levantar-se pela manhã.",
]
NOMES = ["Ana", "Bento", "Clara", "Davi", "Ester", "Fábio", "Gisele", "Hugo", "Irene", "João"]
PLANOS = ["particular", "unimed", "amilcare", "sulamerica"]
TIPOS = ["visita_domiciliar", "telemonitoramento"]


def gerar(n: int = 10, seed: int = 42) -> list[tuple[str, str]]:
    rng = random.Random(seed)
    saida = []
    for i in range(n):
        nome = f"{rng.choice(NOMES)} {i + 1:02d} (sintético)"
        idade = rng.randint(65, 92)
        plano = rng.choice(PLANOS)
        dia = 3 + (i % 20)
        data = f"2026-12-{dia:02d}"
        tipo = rng.choice(TIPOS)
        frases = rng.sample(FRASES, k=rng.randint(2, 4))
        meta = f"{nome}|{idade}|{plano}|{data}|{tipo}"
        saida.append((nome.split()[0].lower() + f"-{i + 1:02d}.txt", meta + "\n" + " ".join(frases)))
    return saida


def main() -> int:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    destino = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "dados/relatorios-sinteticos-extra")
    destino.mkdir(parents=True, exist_ok=True)
    for nome_arq, conteudo in gerar(n):
        (destino / nome_arq).write_text(conteudo, encoding="utf-8")
    print(f"gerou {n} relatórios em {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
