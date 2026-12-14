# What Kenya eats, and how much of it is imported

FAO's food balance sheets account for every commodity a country produces, imports, exports, stores, feeds to animals,
loses and eats. This project rebuilds Kenya's balances from 2010 to 2024, with four neighbours and the regional
totals for comparison, works out how much of the diet comes from imports, and follows the wheat, rice, palm oil,
maize and sugar to the countries that supply them using FAO's detailed trade matrix.

Write-up: https://isaactony.github.io/projects/kenya-food-balance/

## Sources

| Data | Source | Licence |
| --- | --- | --- |
| Food Balances (2010-), every country, bulk download | FAOSTAT, https://www.fao.org/faostat/en/#data/FBS | CC BY 4.0 |
| Suite of Food Security Indicators | FAOSTAT, https://www.fao.org/faostat/en/#data/FS | CC BY 4.0 |
| Annual population | FAOSTAT, https://www.fao.org/faostat/en/#data/OA | CC BY 4.0 |
| Consumer price indices, monthly | FAOSTAT, https://www.fao.org/faostat/en/#data/CP | CC BY 4.0 |
| Detailed trade matrix, every reporter and partner | FAOSTAT, https://www.fao.org/faostat/en/#data/TM | CC BY 4.0 |

The bulk files come from https://bulks-faostat.fao.org/production/ and are not in this repository (they come to
about 490 MB). `ingest/fao_documents.csv` lists each one with its URL, size and SHA-256, and `data/raw/SHA256SUMS`
lists the same hashes.

## How it fits together

- `ingest/download.py` fetches the five zips and records them in the manifest.
- `ingest/extract_fao.py` streams each zip and keeps Kenya, Uganda, Tanzania, Ethiopia, Rwanda, Eastern Africa,
  Africa and the world. From the trade matrix it keeps every row where Kenya is the reporter or the partner, which is
  443,000 of 52 million.
- `ingest/load_raw.py` loads everything into a `raw` schema as text and skips files whose hash hasn't changed.
- `dbt/` builds everything else in Postgres 16:
  - seeds group FAO's commodities into food groups (`item_groups`), map trade items to commodities (`trade_items`)
    and explain every known problem in the source (`known_source_issues`)
  - `int_fbs__wide` turns FAO's long format into one row per area, commodity and year with every element as a column
  - `mart_food_balances` adds import dependency (imports over production plus imports less exports, FAO's
    definition) and self-sufficiency (production over domestic supply)
  - `mart_calorie_sources` and `mart_import_share` work out the calories from imported food, as a low estimate and
    a high one that also counts oil refined in Kenya from imported crude palm oil
  - `mart_trade_partners` puts Kenya's own import records next to what each supplier reported sending to Kenya
  - `mart_food_security` and `mart_food_prices` carry FAO's hunger indicators and consumer prices
  - `mart_checks` has one row per check (production, imports, exports and stocks give supply, the uses add up to
    supply, commodities add up to the grand total, food per person follows from the population, the population
    matches FAO's population dataset, cereal dependency matches FAO's own ratio, palm oil imports match the trade
    records, rice imports match the trade records at the paddy rate), 17,977 in all, with a status and a reason for
    every one that fails
- 32 tests fail the build if any check fails without an explanation, if a row appears twice, if a source file is
  missing or if a ratio falls outside its range.
- `metabase/` defines six dashboards as YAML and deploys them through the Metabase API.
- `powerbi/build_workbook.py` writes the tables behind the Power BI report into one Excel workbook. Power BI reads
  it from this repository's raw URL, and screenshots of the report's three pages are in `docs/images/powerbi/`.
- `analysis/charts.py` draws the article's charts and `analysis/export_csv.py` writes its download files.

## Running it

```bash
docker compose up -d
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -I ingest/download.py
.venv/bin/python -I ingest/extract_fao.py
.venv/bin/python -I ingest/load_raw.py
set -a && . ./.env && set +a && (cd dbt && ../.venv/bin/dbt build --profiles-dir .)
.venv/bin/python -I metabase/connect.py
.venv/bin/python -I metabase/deploy.py --prune
.venv/bin/python -I analysis/charts.py docs/charts
.venv/bin/python -I analysis/export_csv.py docs/data
.venv/bin/python -I powerbi/build_workbook.py powerbi/kenya_food_balance.xlsx
```

`.env` needs `WAREHOUSE_PASSWORD`, `METABASE_READER_PASSWORD`, `MB_URL` and `MB_API_KEY`.

## Things to know about the data

FAO's balance sheet carries rice as unmilled paddy. Its import figure is the milled tonnage in the trade matrix
divided by 0.63 in every year Kenya reported except 2016 to 2018. Kenya filed no trade report to FAO for 2011, 2012,
2014 and 2015, and the trade matrix stops at 2023. Russia filed no export records for Kenya in 2022 and 2023, so the
supplier side of the wheat trade drops away in those years while Kenya's own records show Russia as the largest
supplier.
