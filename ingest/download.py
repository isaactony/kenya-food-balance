"""Download FAOSTAT's bulk files and record each one's URL, size and SHA-256 in ingest/fao_documents.csv.

The files are FAO's public bulk downloads (https://www.fao.org/faostat/en/#data), listed in
https://bulks-faostat.fao.org/production/datasets_E.json. Each zip covers every country. The extract step keeps
Kenya and the comparison countries.
"""
import csv, hashlib, sys, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "fao"
MANIFEST = ROOT / "ingest" / "fao_documents.csv"
BASE = "https://bulks-faostat.fao.org/production/"
FILES = {
    "FBS": "FoodBalanceSheets_E_All_Data_(Normalized).zip",
    "FS": "Food_Security_Data_E_All_Data_(Normalized).zip",
    "OA": "Population_E_All_Data_(Normalized).zip",
    "CP": "ConsumerPriceIndices_E_All_Data_(Normalized).zip",
    "TM": "Trade_DetailedTradeMatrix_E_All_Data_(Normalized).zip",
}


def main(only=None):
    RAW.mkdir(parents=True, exist_ok=True)
    rows = {r["dataset"]: r for r in csv.DictReader(MANIFEST.open())} if MANIFEST.exists() else {}
    s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (public data research)"
    for code, name in FILES.items():
        if only and only != code:
            continue
        path = RAW / name
        if not path.exists():
            tmp = path.with_suffix(".part")
            for attempt in range(4):
                try:
                    with s.get(BASE + name, stream=True, timeout=120) as r:
                        r.raise_for_status()
                        with tmp.open("wb") as f:
                            for chunk in r.iter_content(1 << 20):
                                f.write(chunk)
                    break
                except requests.RequestException as e:
                    print(f"{name}: retrying after {type(e).__name__}")
                    time.sleep(15 * (attempt + 1))
            else:
                raise RuntimeError(f"gave up on {name}")
            tmp.rename(path)
        h = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        rows[code] = {"dataset": code, "file": name, "url": BASE + name, "bytes": path.stat().st_size, "sha256": h.hexdigest()}
        print(f"{name}: {path.stat().st_size:,} bytes")
        with MANIFEST.open("w", newline="") as f:
            w = csv.DictWriter(f, ["dataset", "file", "url", "bytes", "sha256"]); w.writeheader()
            w.writerows(rows[k] for k in sorted(rows))


if __name__ == "__main__":
    main(*sys.argv[1:])
