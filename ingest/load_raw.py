"""Load the extracted FAOSTAT files and the download manifest into the warehouse's raw schema, as text.

Usage: python -I ingest/load_raw.py

Column names are lower-cased with spaces and brackets turned into underscores. Each source's SHA-256 goes into
raw._loads, and an unchanged source is skipped.
"""
import csv, hashlib, os, re
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
SOURCES = {
    "food_balances": ROOT / "data/extracted/food_balances.csv",
    "food_security": ROOT / "data/extracted/food_security.csv",
    "population": ROOT / "data/extracted/population.csv",
    "consumer_prices": ROOT / "data/extracted/consumer_prices.csv",
    "trade_matrix": ROOT / "data/extracted/trade_matrix.csv",
    "fao_documents": ROOT / "ingest/fao_documents.csv",
}


def column(name):
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", name.lower())).strip("_")


def main():
    with psycopg.connect(host=os.environ["WAREHOUSE_HOST"], port=os.environ["WAREHOUSE_PORT"],
                         dbname=os.environ["WAREHOUSE_DB"], user=os.environ["WAREHOUSE_USER"],
                         password=os.environ["WAREHOUSE_PASSWORD"]) as conn, conn.cursor() as cur:
        cur.execute("create schema if not exists raw")
        cur.execute("create table if not exists raw._loads (source text primary key, sha256 text, row_count int, loaded_at timestamptz default now())")
        for table, path in SOURCES.items():
            if not path.exists():
                print(f"{table}: {path.name} not found, skipped"); continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            cur.execute("select sha256 from raw._loads where source = %s", (table,))
            row = cur.fetchone()
            if row and row[0] == digest:
                print(f"{table}: unchanged"); continue
            reader = csv.reader(path.open(newline="", encoding="utf-8"))
            cols = [column(c) for c in next(reader)]
            cur.execute(f"drop table if exists raw.{table} cascade")
            cur.execute(f"create table raw.{table} ({', '.join(c + ' text' for c in cols)})")
            n = 0
            with cur.copy(f"copy raw.{table} ({', '.join(cols)}) from stdin") as cp:
                for r in reader:
                    cp.write_row([v if v != "" else None for v in r]); n += 1
            cur.execute("insert into raw._loads (source, sha256, row_count) values (%s, %s, %s) on conflict (source) do update"
                        " set sha256 = excluded.sha256, row_count = excluded.row_count, loaded_at = now()", (table, digest, n))
            print(f"{table}: {n:,} rows")
        conn.commit()


if __name__ == "__main__":
    main()
