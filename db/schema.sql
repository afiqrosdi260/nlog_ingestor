-- NLOG Ingestion Database Schema
-- Run once: psql -U <user> -d <dbname> -f db/schema.sql

CREATE TABLE IF NOT EXISTS boreholes (
    id              SERIAL PRIMARY KEY,
    raw             JSONB NOT NULL,          -- all columns from CSV as-is
    ingested_at     TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS production (
    id              SERIAL PRIMARY KEY,
    raw             JSONB NOT NULL,
    ingested_at     TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS annual_reports (
    id              SERIAL PRIMARY KEY,
    report_year     SMALLINT NOT NULL,
    sheet_name      TEXT,
    raw             JSONB NOT NULL,
    ingested_at     TIMESTAMPTZ DEFAULT NOW()
);

-- REST API / discovered endpoint responses (one row per endpoint call)
CREATE TABLE IF NOT EXISTS api_responses (
    id              SERIAL PRIMARY KEY,
    endpoint_name   TEXT NOT NULL,
    source_file     TEXT NOT NULL,
    payload         JSONB NOT NULL,
    ingested_at     TIMESTAMPTZ DEFAULT NOW()
);

-- Audit log: every file downloaded by the pipeline
CREATE TABLE IF NOT EXISTS ingested_files (
    id              SERIAL PRIMARY KEY,
    key             TEXT NOT NULL,
    file_path       TEXT NOT NULL,
    file_size_bytes BIGINT,
    format          TEXT,
    ingested_at     TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (file_path)
);
