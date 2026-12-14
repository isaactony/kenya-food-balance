"""Export the article's download files from the marts. Usage: python -I analysis/export_csv.py <out dir>"""
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

EXPORTS = {
    "food_balances": """select area, item, is_aggregate, year, production_kt, imports_kt, exports_kt, stock_variation_kt,
        domestic_supply_kt, food_kt, feed_kt, seed_kt, losses_kt, processing_kt, other_uses_kt, tourist_kt, residuals_kt,
        food_kg_per_person_year, kcal_per_person, protein_g_per_person, fat_g_per_person, fao_import_dependency_pct,
        round(import_dependency, 4) as import_dependency, round(self_sufficiency, 4) as self_sufficiency, population_thousands, flags
        from marts.mart_food_balances order by area, item, year""",
    "calorie_sources": """select area, year, group_name, round(kcal_per_person, 2) as kcal_per_person,
        round(imported_kcal_low, 2) as imported_kcal_low, round(imported_kcal_high, 2) as imported_kcal_high,
        round(protein_g_per_person, 2) as protein_g_per_person from marts.mart_calorie_sources order by area, year, group_name""",
    "import_share": """select area, year, round(kcal_per_person, 1) as kcal_per_person, round(import_share_low, 4) as import_share_low,
        round(import_share_high, 4) as import_share_high from marts.mart_import_share order by area, year""",
    "trade_partners": """select commodity_group, partner, year, kenya_reported_t, kenya_reported_usd_k, partner_reported_t
        from marts.mart_trade_partners order by commodity_group, year, partner""",
    "food_security": """select area, indicator, period_label, year, value, value_text, unit, flag
        from marts.mart_food_security order by area, indicator, year""",
    "food_prices": """select area, month, food_index, general_index, food_inflation_pct, round(general_inflation_pct, 2) as general_inflation_pct
        from marts.mart_food_prices order by area, month""",
    "checks": "select * from marts.mart_checks order by check_name, area, item, year",
}


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with psycopg.connect(host=os.environ["WAREHOUSE_HOST"], port=os.environ["WAREHOUSE_PORT"], dbname=os.environ["WAREHOUSE_DB"],
                         user=os.environ["WAREHOUSE_USER"], password=os.environ["WAREHOUSE_PASSWORD"]) as conn:
        for name, sql in EXPORTS.items():
            with conn.cursor() as cur, open(out / f"{name}.csv", "wb") as f:
                with cur.copy(f"copy ({sql}) to stdout with csv header") as copy:
                    for chunk in copy:
                        f.write(chunk)
            print(name, sum(1 for _ in open(out / f"{name}.csv")) - 1, "rows", (out / f"{name}.csv").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv[1])
