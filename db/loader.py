"""
Module D: PostgreSQL Loader
Reads everything from data/raw/ and loads it into PostgreSQL.
Uses psycopg (v3) which supports Python 3.14.
"""

import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

import pandas as pd
import psycopg
from psycopg.rows import dict_row
from loguru import logger

RAW_DIR = Path(__file__).parent.parent / "data" / "raw"
SCHEMA_FILE = Path(__file__).parent / "schema.sql"


def get_conn():
    return psycopg.connect(
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=os.environ.get("POSTGRES_PORT", 5434),
        dbname=os.environ.get("POSTGRES_DB", "nlogdb"),
        user=os.environ.get("POSTGRES_USER", "welluser"),
        password=os.environ.get("POSTGRES_PASSWORD", ""),
        sslmode=os.environ.get("POSTGRES_SSLMODE", "disable"),
    )


def apply_schema(conn):
    conn.execute(SCHEMA_FILE.read_text())
    conn.commit()
    logger.info("Schema applied")


def load_csv(conn, csv_path: Path, table: str):
    df = pd.read_csv(csv_path, dtype=str).fillna("")
    rows = [json.dumps(r) for r in df.to_dict(orient="records")]
    if not rows:
        logger.warning(f"No rows in {csv_path}")
        return 0
    with conn.cursor() as cur:
        cur.executemany(f"INSERT INTO {table} (raw) VALUES (%s::jsonb)", [(r,) for r in rows])
    conn.commit()
    logger.success(f"Loaded {len(rows)} rows → {table} from {csv_path.name}")
    return len(rows)


def load_annual_reports(conn):
    total = 0
    for xlsx in sorted(RAW_DIR.glob("annual_report_*/*.xlsx")):
        year_match = re.search(r"(\d{4})", xlsx.parent.name)
        year = int(year_match.group(1)) if year_match else 0
        xf = pd.ExcelFile(xlsx)
        for sheet in xf.sheet_names:
            df = xf.parse(sheet, dtype=str).fillna("")
            rows = df.to_dict(orient="records")
            if not rows:
                continue
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO annual_reports (report_year, sheet_name, raw) VALUES (%s, %s, %s::jsonb)",
                    [(year, sheet, json.dumps(r)) for r in rows],
                )
            conn.commit()
            total += len(rows)
        logger.success(f"Loaded {xlsx.name} (year={year})")
    return total


def load_api_responses(conn):
    total = 0
    for json_file in sorted((RAW_DIR / "api").glob("*.json")):
        try:
            payload = json.loads(json_file.read_text())
        except Exception as e:
            logger.warning(f"Skip {json_file.name}: {e}")
            continue
        if not isinstance(payload, (dict, list)):
            payload = {"value": payload}
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO api_responses (endpoint_name, source_file, payload) VALUES (%s, %s, %s::jsonb)",
                (json_file.stem, str(json_file), json.dumps(payload)),
            )
        conn.commit()
        total += 1
        logger.success(f"Loaded api/{json_file.name}")
    return total


def log_ingested_files(conn):
    rows = []
    for f in sorted(RAW_DIR.rglob("*")):
        if not f.is_file():
            continue
        key = f.parent.name if f.parent != RAW_DIR else "root"
        rows.append((key, str(f), f.stat().st_size, f.suffix.lstrip(".")))
    if not rows:
        return 0
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO ingested_files (key, file_path, file_size_bytes, format)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (file_path) DO NOTHING
            """,
            rows,
        )
    conn.commit()
    logger.success(f"Logged {len(rows)} files in ingested_files")
    return len(rows)


def run_loader():
    conn = get_conn()
    logger.info(f"Connected to PostgreSQL: {os.environ.get('POSTGRES_DB')}@{os.environ.get('POSTGRES_HOST')}")

    apply_schema(conn)

    borehole_csv = RAW_DIR / "boreholes" / "borehole_overview.csv"
    if borehole_csv.exists():
        load_csv(conn, borehole_csv, "boreholes")
    else:
        logger.warning("borehole_overview.csv not found — run Module B first")

    production_csv = RAW_DIR / "production" / "production_well.csv"
    if production_csv.exists():
        load_csv(conn, production_csv, "production")
    else:
        logger.warning("production_well.csv not found — run Module B first")

    load_annual_reports(conn)

    if (RAW_DIR / "api").exists():
        load_api_responses(conn)

    log_ingested_files(conn)

    conn.close()
    logger.info("DB load complete")


if __name__ == "__main__":
    run_loader()
