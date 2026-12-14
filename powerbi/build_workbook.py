"""Write the tables the Power BI report is built on into one Excel workbook, each sheet a named Excel table.

Usage: python -I powerbi/build_workbook.py powerbi/kenya_food_balance.xlsx
"""
import os
import sys
from pathlib import Path

import pandas as pd
import psycopg
from dotenv import load_dotenv
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
STAPLES = {"Wheat and products": "Wheat", "Rice and products": "Rice", "Vegetable Oils": "Vegetable oils",
           "Maize and products": "Maize", "Sugar (Raw Equivalent)": "Sugar", "Milk - Excluding Butter": "Milk",
           "Beans": "Beans", "Potatoes and products": "Potatoes"}
TABLES = {
    "Staples": f"""select case item {' '.join(f"when '{k}' then '{v}'" for k, v in STAPLES.items())} end as "Food",
        year as "Year", production_kt as "Production kt", imports_kt as "Imports kt", exports_kt as "Exports kt",
        round(import_dependency, 4) as "Import dependency", food_kg_per_person_year as "Food kg per person",
        kcal_per_person as "Calories per person"
        from marts.mart_food_balances where area = 'Kenya' and item in ({', '.join(f"'{k}'" for k in STAPLES)}) order by 1, 2""",
    "Calories": """select area as "Area", year as "Year", group_name as "Food group",
        round(kcal_per_person - imported_kcal_low, 1) as "Calories grown", round(imported_kcal_low, 1) as "Calories imported"
        from marts.mart_calorie_sources order by 1, 2, 3""",
    "ImportShare": """select area as "Area", year as "Year", round(import_share_low, 4) as "Share of calories imported",
        round(kcal_per_person, 0) as "Calories per person" from marts.mart_import_share order by 1, 2""",
    "Suppliers": """select commodity_group as "Commodity", partner as "Supplier", year as "Year",
        kenya_reported_t as "Tonnes", kenya_reported_usd_k as "US$ thousand", partner_reported_t as "Tonnes by supplier's records"
        from marts.mart_trade_partners where year >= 2010 order by 1, 3, 2""",
    "Prices": """select f.month as "Month", round(100 * f.food_index / b.food_index, 2) as "Food prices",
        round(100 * f.general_index / b.general_index, 2) as "All prices", f.food_inflation_pct / 100 as "Food inflation"
        from marts.mart_food_prices f join marts.mart_food_prices b on b.area = f.area and b.month = '2010-01-01'
        where f.area = 'Kenya' and f.month >= '2010-01-01' order by 1""",
    "Hunger": """select area as "Area", indicator as "Indicator", period_label as "Period", year as "Year", value / 100 as "Share"
        from marts.mart_food_security where year >= 2010 and indicator like '%\\%%' escape '\\' and value is not null
        and indicator not like 'Food imports%' and indicator not like 'Dietary%' order by 1, 2, 4""",
}


def main(out):
    wb = Workbook()
    wb.remove(wb.active)
    with psycopg.connect(host=os.environ["WAREHOUSE_HOST"], port=os.environ["WAREHOUSE_PORT"], dbname=os.environ["WAREHOUSE_DB"],
                         user=os.environ["WAREHOUSE_USER"], password=os.environ["WAREHOUSE_PASSWORD"]) as conn:
        for name, sql in TABLES.items():
            cur = conn.execute(sql)
            cols = [d.name for d in cur.description]
            rows = cur.fetchall()
            ws = wb.create_sheet(name)
            ws.append(cols)
            for r in rows:
                ws.append([float(v) if v.__class__.__name__ == "Decimal" else v for v in r])
            ref = f"A1:{get_column_letter(len(cols))}{len(rows) + 1}"
            t = Table(displayName=name, ref=ref)
            t.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
            ws.add_table(t)
            print(name, len(rows), "rows")
    wb.save(out)


if __name__ == "__main__":
    main(sys.argv[1])
