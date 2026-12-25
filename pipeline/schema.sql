-- DDL idêntico em PostgreSQL local e Google Cloud SQL
CREATE TABLE IF NOT EXISTS pacientes (
  id           SERIAL PRIMARY KEY,
  nome_ficticio TEXT NOT NULL,
  idade        INT,
  plano        TEXT
);

CREATE TABLE IF NOT EXISTS atendimentos (
  id            SERIAL PRIMARY KEY,
  paciente_id   INT REFERENCES pacientes(id),
  data          DATE NOT NULL,
  tipo          TEXT,                -- visita_domiciliar, telemonitoramento...
  relatorio_txt TEXT NOT NULL        -- fonte não estruturada
);

CREATE TABLE IF NOT EXISTS extracoes_clinicas (
  id             SERIAL PRIMARY KEY,
  atendimento_id INT REFERENCES atendimentos(id),
  condicao       TEXT NOT NULL,      -- condição clínica extraída
  cid10_sugerido TEXT,
  gravidade      TEXT,               -- leve | moderada | grave
  trecho_fonte   TEXT,              -- citação: rastreabilidade
  confianca      REAL,              -- score do modelo
  modelo         TEXT,              -- ex: gemini-2.5-flash
  validado       BOOLEAN DEFAULT FALSE,
  criado_em      TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_extracoes_atendimento ON extracoes_clinicas(atendimento_id);
CREATE INDEX IF NOT EXISTS idx_extracoes_condicao    ON extracoes_clinicas(condicao);
