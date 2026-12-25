PY ?= .venv/bin/python

.PHONY: help run run-extra kpis fhir ics api test lint compose-up

help:
	@echo 'run: processa relatórios base | run-extra: lote extra | kpis | fhir | ics | api | test | lint | compose-up'

run:
	$(PY) pipeline/extrair.py dados/relatorios-sinteticos/

run-extra:
	$(PY) pipeline/extrair.py dados/relatorios-sinteticos-extra/

kpis:
	$(PY) pipeline/relatorio_kpis.py

fhir:
	$(PY) pipeline/export_fhir.py

ics:
	$(PY) pipeline/export_ics.py

api:
	$(PY) -m uvicorn pipeline.api:app --reload

test:
	$(PY) -m pytest -q

lint:
	$(PY) -m ruff check .

compose-up:
	docker compose up -d db
