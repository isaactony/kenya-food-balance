"""Stream each FAOSTAT bulk zip and keep only Kenya, the comparison countries and the regional totals.

Food balances, food security indicators, population and consumer prices keep rows whose area is in AREAS. The
detailed trade matrix keeps rows where Kenya is the reporter or the partner, so both Kenya's own import figures and
what its suppliers say they sent are available.
"""
import csv, io, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "fao"
OUT = ROOT / "data" / "extracted"
KENYA = "114"
AREAS = {"114": "Kenya", "226": "Uganda", "215": "Tanzania", "238": "Ethiopia", "184": "Rwanda",
         "5101": "Eastern Africa", "5100": "Africa", "5000": "World"}
DATASETS = {
    "food_balances": "FoodBalanceSheets_E_All_Data_(Normalized).zip",
    "food_security": "Food_Security_Data_E_All_Data_(Normalized).zip",
    "population": "Population_E_All_Data_(Normalized).zip",
    "consumer_prices": "ConsumerPriceIndices_E_All_Data_(Normalized).zip",
    "trade_matrix": "Trade_DetailedTradeMatrix_E_All_Data_(Normalized).zip",
}


def keep(row, name):
    if name == "trade_matrix":
        return row["Reporter Country Code"] == KENYA or row["Partner Country Code"] == KENYA
    return row["Area Code"] in AREAS


def main(only=None):
    OUT.mkdir(parents=True, exist_ok=True)
    for name, zname in DATASETS.items():
        if only and only != name:
            continue
        z = zipfile.ZipFile(RAW / zname)
        member = next(m for m in z.namelist() if m.endswith("(Normalized).csv"))
        with z.open(member) as f, (OUT / f"{name}.csv").open("w", newline="") as out:
            reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))
            fields = [c for c in reader.fieldnames if c]
            w = csv.DictWriter(out, fields, extrasaction="ignore")
            w.writeheader()
            n = kept = 0
            for row in reader:
                n += 1
                if keep(row, name):
                    w.writerow({k: (row[k] or "").lstrip("'") for k in fields}); kept += 1
        print(f"{name}: kept {kept:,} of {n:,} rows from {member}")


if __name__ == "__main__":
    main(*sys.argv[1:])
