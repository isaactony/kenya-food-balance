"""Draw the food balance article's charts from the warehouse.

Usage: python -I analysis/charts.py docs/charts [chart ...]

Colours: blue for food grown in Kenya, orange for food imported, grey for everything else. Every chart has a plain
title and a source line.
"""
import os
import sys
import warnings
from decimal import Decimal
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import psycopg  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

warnings.filterwarnings("ignore", message="pandas only supports SQLAlchemy")
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

INK, INK_2, RULE = "#191919", "#666666", "#e3e3e0"
BLUE, ORANGE, MUTED, LIGHT, GREY = "#2370cd", "#f47230", "#b6d5f8", "#84b9f3", "#c9c9c6"
PALE_ORANGE = "#fde3d6"
FBS = "Source: FAOSTAT Food Balances (2010-), Kenya, released 2026."
FBS_REGION = "Source: FAOSTAT Food Balances (2010-), released 2026. Imported calories use each commodity's import dependency."
FS = "Source: FAOSTAT Suite of Food Security Indicators, released 2026. Three-year averages, plotted at the middle year."
CPI = "Source: FAOSTAT Consumer Price Indices (from national statistics, KNBS for Kenya)."
TM = "Source: FAOSTAT Detailed Trade Matrix, imports as reported by Kenya, in tonnes."

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 10, "text.color": INK, "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2,
    "axes.edgecolor": RULE, "figure.dpi": 100, "savefig.dpi": 200,
})


def query(sql):
    with psycopg.connect(host=os.environ["WAREHOUSE_HOST"], port=os.environ["WAREHOUSE_PORT"],
                         dbname=os.environ["WAREHOUSE_DB"], user=os.environ["WAREHOUSE_USER"],
                         password=os.environ["WAREHOUSE_PASSWORD"]) as conn:
        d = pd.read_sql(sql, conn)
    for c in d.columns:
        if d[c].map(lambda v: isinstance(v, Decimal)).any():
            d[c] = d[c].astype(float)
    return d


def titles(fig, title, subtitle, source):
    h = fig.get_figheight()
    fig.text(0.02, 1 - 0.12 / h, title, fontsize=14, fontweight="bold", va="top")
    fig.text(0.02, 1 - 0.42 / h, subtitle, fontsize=10, color=INK_2, va="top")
    fig.text(0.02, 0.015, source, fontsize=8, color=INK_2, va="bottom")


def plain_axes(ax, grid_axis="y"):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis=grid_axis, color=RULE, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def save(fig, out, name):
    fig.savefig(out / f"{name}.png")
    plt.close(fig)


def kt(v, _=None):
    if v == 0:
        return "0"
    return f"{v / 1000:,.1f}m t" if v >= 1000 else f"{v:,.0f}k t"


def pct(v, _=None):
    return f"{v:,.0f}%"


def balance(item):
    return query(f"""select year, coalesce(production_kt, 0) as production_kt, coalesce(imports_kt, 0) as imports_kt,
                            coalesce(exports_kt, 0) as exports_kt, import_dependency, food_kg_per_person_year
                     from marts.mart_food_balances where area = 'Kenya' and item = '{item}' order by year""")


# --------------------------------------------------------------------------------------------------
def calorie_sources(out):
    d = query("""select group_name, kcal_per_person, imported_kcal_low from marts.mart_calorie_sources
                 where area = 'Kenya' and year = 2024 order by kcal_per_person""")
    d10 = query("""select group_name, kcal_per_person as kcal_2010 from marts.mart_calorie_sources
                   where area = 'Kenya' and year = 2010""")
    d = d.merge(d10, on="group_name", how="left")
    order = d[d["group_name"] != "Everything else"].sort_values("kcal_per_person")
    d = pd.concat([d[d["group_name"] == "Everything else"], order])
    fig, ax = plt.subplots(figsize=(10, 6))
    fig.subplots_adjust(left=0.2, right=0.95, top=0.83, bottom=0.12)
    y = np.arange(len(d))
    home = d["kcal_per_person"] - d["imported_kcal_low"]
    ax.barh(y, home, color=BLUE, height=0.62)
    ax.barh(y, d["imported_kcal_low"], left=home, color=ORANGE, height=0.62)
    ax.scatter(d["kcal_2010"], y, marker="|", s=260, color=INK, linewidths=1.6, zorder=3)
    for i, r in enumerate(d.itertuples()):
        ax.text(r.kcal_per_person + 8, i, f"{r.kcal_per_person:,.0f}", va="center", fontsize=9)
    ax.set_yticks(y, d["group_name"])
    plain_axes(ax, "x")
    ax.set_xlabel("Calories per person per day, 2024")
    ax.legend(handles=[Patch(color=BLUE, label="Grown in Kenya"), Patch(color=ORANGE, label="Imported"),
                       plt.Line2D([], [], color=INK, marker="|", linestyle="", markersize=14, label="2010 level")],
              loc="lower right", frameon=False, fontsize=9)
    total = d["kcal_per_person"].sum()
    titles(fig, "Maize still feeds Kenya, but most of its wheat and rice calories are imported",
           f"Calories available per person per day in 2024 ({total:,.0f} in all), by food group, split by "
           "where the food came from", FBS)
    save(fig, out, "calorie_sources")


def import_share(out):
    d = query("""select area, year, import_share_low * 100 as low, import_share_high * 100 as high
                 from marts.mart_import_share order by area, year""")
    fig, ax = plt.subplots(figsize=(10, 5.4))
    fig.subplots_adjust(left=0.07, right=0.83, top=0.8, bottom=0.12)
    labels = []
    for area, g in d.groupby("area"):
        if area == "Kenya":
            continue
        style = dict(color=INK_2, linewidth=1.6, linestyle=(0, (4, 2))) if area in ("World", "Africa") else dict(color=GREY, linewidth=1.4)
        ax.plot(g["year"], g["low"], **style)
        labels.append([g["low"].iloc[-1], f"{area} {g['low'].iloc[-1]:.0f}%", INK_2, "normal"])
    k = d[d["area"] == "Kenya"]
    ax.fill_between(k["year"], k["low"], k["high"], color=PALE_ORANGE, linewidth=0)
    ax.plot(k["year"], k["low"], color=ORANGE, linewidth=2.4)
    labels.append([k["low"].iloc[-1], f"Kenya {k['low'].iloc[-1]:.0f}%", ORANGE, "bold"])
    labels.sort()
    for i in range(1, len(labels)):
        labels[i][0] = max(labels[i][0], labels[i - 1][0] + 1.9)
    for yv, text, color, weight in labels:
        ax.text(2024.3, yv, text, va="center", fontsize=9, color=color, fontweight=weight)
    ax.text(2010.2, 44, "Shaded: also counting oil refined in Kenya from imported crude palm oil", fontsize=8.5, color=INK_2)
    r = k[k["year"] == 2010].iloc[0]
    ax.text(2010, r["low"] - 2.6, f"{r['low']:.0f}%", ha="center", fontsize=10, fontweight="bold")
    plain_axes(ax)
    ax.set_xlim(2009.6, 2024.6)
    ax.set_ylim(0, 47)
    ax.yaxis.set_major_formatter(pct)
    titles(fig, "More than a quarter of Kenya's calories now come from imports",
           "Share of calories per person that came from imported food, Kenya against its neighbours and the world",
           FBS_REGION)
    save(fig, out, "import_share")


def production_vs_imports(out, item, name, title, subtitle):
    d = balance(item)
    fig, ax = plt.subplots(figsize=(10, 5.2))
    fig.subplots_adjust(left=0.08, right=0.97, top=0.8, bottom=0.12)
    ax.bar(d["year"], d["production_kt"], color=BLUE, width=0.66)
    ax.bar(d["year"], d["imports_kt"], bottom=d["production_kt"], color=ORANGE, width=0.66)
    for r in d.itertuples():
        if r.import_dependency is not None and not np.isnan(r.import_dependency):
            ax.text(r.year, r.production_kt + r.imports_kt + d[["production_kt", "imports_kt"]].sum(axis=1).max() * 0.015,
                    f"{r.import_dependency:.0%}", ha="center", fontsize=8.5, color=ORANGE, fontweight="bold")
    plain_axes(ax)
    ax.set_xticks(d["year"], [str(y) if y % 2 == 0 else "" for y in d["year"]])
    ax.yaxis.set_major_formatter(kt)
    ax.legend(handles=[Patch(color=BLUE, label="Grown or made in Kenya"), Patch(color=ORANGE, label="Imported")],
              loc="upper left", frameon=False, fontsize=9)
    titles(fig, title, subtitle, FBS)
    save(fig, out, name)


def wheat(out):
    production_vs_imports(out, "Wheat and products", "wheat",
                          "Kenya grows less wheat than in 2010 and imports almost all of it",
                          "Wheat, thousand tonnes a year. Import dependency above each bar: imports over production plus "
                          "imports less exports")


def rice(out):
    production_vs_imports(out, "Rice and products", "rice",
                          "Rice imports tripled as Kenyans ate more of it",
                          "Rice (paddy equivalent, as FAO holds it in the balance sheets), thousand tonnes a year, with import dependency above each bar")


def oils(out):
    production_vs_imports(out, "Vegetable Oils", "oils",
                          "Three quarters of Kenya's cooking oil supply is imported",
                          "Vegetable oils, thousand tonnes a year, with import dependency above each bar. Oil refined "
                          "in Kenya from imported crude counts as made in Kenya")


def dependency(out):
    items = {"Wheat and products": ("Wheat", ORANGE, 2.4), "Rice and products": ("Rice", "#c4501a", 2.0),
             "Vegetable Oils": ("Vegetable oils", "#f8a170", 2.0), "Sugar (Raw Equivalent)": ("Sugar", GREY, 1.4),
             "Maize and products": ("Maize", BLUE, 2.0)}
    d = query("""select item, year, import_dependency * 100 as dep from marts.mart_food_balances
                 where area = 'Kenya' and item in ('Wheat and products', 'Rice and products', 'Vegetable Oils',
                 'Sugar (Raw Equivalent)', 'Maize and products') order by item, year""")
    fig, ax = plt.subplots(figsize=(10, 5.4))
    fig.subplots_adjust(left=0.07, right=0.84, top=0.8, bottom=0.12)
    labels = []
    for item, (label, color, lw) in items.items():
        g = d[d["item"] == item]
        ax.plot(g["year"], g["dep"], color=color, linewidth=lw)
        labels.append([g["dep"].iloc[-1], label, color])
    labels.sort()
    for i in range(1, len(labels)):
        labels[i][0] = max(labels[i][0], labels[i - 1][0] + 5)
    for yv, label, color in labels:
        ax.text(2024.3, yv, f"{label}", va="center", fontsize=9.5, color=INK, fontweight="bold")
        ax.plot([2024.05, 2024.25], [yv, yv], color=color, linewidth=2)
    plain_axes(ax)
    ax.set_xlim(2009.6, 2024.6)
    ax.set_ylim(0, 105)
    ax.yaxis.set_major_formatter(pct)
    titles(fig, "Wheat, rice and cooking oil depend on imports. Maize and sugar swing with the harvest",
           "Import dependency of Kenya's main staples: imports over production plus imports less exports", FBS)
    save(fig, out, "dependency")


def drought_years(out):
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), sharey=False)
    fig.subplots_adjust(left=0.08, right=0.97, top=0.78, bottom=0.12, wspace=0.25)
    for ax, (item, label) in zip(axes, [("Maize and products", "Maize"), ("Sugar (Raw Equivalent)", "Sugar")]):
        d = balance(item)
        ax.bar(d["year"], d["imports_kt"], color=ORANGE, width=0.66)
        ax.plot(d["year"], d["production_kt"], color=BLUE, linewidth=2, marker="o", markersize=4)
        top = d.loc[d["imports_kt"].idxmax()]
        ax.text(top["year"], top["imports_kt"] + 60, f"{int(top['year'])}\n{top['imports_kt']:,.0f}k t", ha="center", fontsize=9,
                fontweight="bold", color=ORANGE)
        plain_axes(ax)
        ax.set_xticks(d["year"], [str(y) if y % 4 == 2 else "" for y in d["year"]])
        ax.yaxis.set_major_formatter(kt)
        ax.set_title(label, loc="left", fontsize=11, fontweight="bold")
        ax.set_ylim(0, max(d["production_kt"].max(), d["imports_kt"].max()) * 1.2)
    axes[0].legend(handles=[plt.Line2D([], [], color=BLUE, marker="o", markersize=4, label="Production"),
                            Patch(color=ORANGE, label="Imports")], loc="upper left", bbox_to_anchor=(0, 0.56),
                   frameon=False, fontsize=9)
    titles(fig, "Maize and sugar imports jump in bad harvest years, then fall back",
           "Production and imports, thousand tonnes a year", FBS)
    save(fig, out, "drought_years")


def diet_shift(out):
    d = query("""select item, avg(food_kg_per_person_year) filter (where year between 2010 and 2012) as early,
                        avg(food_kg_per_person_year) filter (where year between 2022 and 2024) as late
                 from marts.mart_food_balances where area = 'Kenya' and item in ('Maize and products', 'Wheat and products',
                 'Rice and products', 'Sugar (Raw Equivalent)', 'Vegetable Oils', 'Milk - Excluding Butter', 'Beans',
                 'Potatoes and products', 'Bananas')
                 group by item""")
    names = {"Maize and products": "Maize", "Wheat and products": "Wheat", "Rice and products": "Rice",
             "Sugar (Raw Equivalent)": "Sugar", "Vegetable Oils": "Vegetable oils", "Milk - Excluding Butter": "Milk",
             "Beans": "Beans", "Potatoes and products": "Potatoes", "Bananas": "Bananas"}
    d["name"] = d["item"].map(names)
    d["change"] = d["late"] - d["early"]
    d = d.sort_values("change")
    fig, ax = plt.subplots(figsize=(10, 5.6))
    fig.subplots_adjust(left=0.15, right=0.95, top=0.8, bottom=0.12)
    y = np.arange(len(d))
    for i, r in enumerate(d.itertuples()):
        color = ORANGE if r.change > 0 else BLUE
        ax.plot([r.early, r.late], [i, i], color=color, linewidth=2.2)
        ax.scatter([r.early], [i], color="white", edgecolors=INK_2, s=46, zorder=3, linewidths=1.4)
        ax.scatter([r.late], [i], color=color, s=60, zorder=3)
        ax.text(max(r.early, r.late) + 2, i, f"{r.change:+.1f} kg", va="center", fontsize=9, color=INK)
    ax.set_yticks(y, d["name"])
    plain_axes(ax, "x")
    ax.set_xlabel("Kilograms per person per year")
    ax.legend(handles=[plt.Line2D([], [], marker="o", color="white", markeredgecolor=INK_2, markersize=7, label="2010 to 2012"),
                       plt.Line2D([], [], marker="o", color=INK_2, linestyle="", markersize=7, label="2022 to 2024")],
              loc="center right", bbox_to_anchor=(1.0, 0.45), frameon=False, fontsize=9)
    titles(fig, "Kenyans eat less maize and wheat per head than in 2010, and more rice and sugar",
           "Food available per person per year, average of 2010 to 2012 against 2022 to 2024", FBS)
    save(fig, out, "diet_shift")


def neighbours(out):
    d = query("""select area, import_dependency * 100 as dep, item from marts.mart_food_balances
                 where year = 2024 and item in ('Cereals - Excluding Beer', 'Vegetable Oils')
                 and area in ('Kenya', 'Uganda', 'Tanzania', 'Ethiopia', 'Rwanda', 'Eastern Africa', 'Africa', 'World')""")
    p = d.pivot(index="area", columns="item", values="dep").sort_values("Cereals - Excluding Beer")
    fig, axes = plt.subplots(1, 2, figsize=(10, 5), sharey=True)
    fig.subplots_adjust(left=0.15, right=0.96, top=0.78, bottom=0.12, wspace=0.12)
    y = np.arange(len(p))
    for ax, col, label in zip(axes, ["Cereals - Excluding Beer", "Vegetable Oils"], ["Cereals", "Vegetable oils"]):
        colors = [ORANGE if a == "Kenya" else (INK_2 if a in ("Africa", "World", "Eastern Africa") else GREY) for a in p.index]
        ax.barh(y, p[col], color=colors, height=0.62)
        for i, v in enumerate(p[col]):
            ax.text(v + 1.5, i, f"{v:.0f}%", va="center", fontsize=9, fontweight="bold" if p.index[i] == "Kenya" else "normal")
        plain_axes(ax, "x")
        ax.set_xlim(0, 110)
        ax.xaxis.set_major_formatter(pct)
        ax.set_title(label, loc="left", fontsize=11, fontweight="bold")
    axes[0].set_yticks(y, p.index)
    titles(fig, "Kenya imports half its cereals, more than any neighbour",
           "Import dependency in 2024: imports over production plus imports less exports", FBS_REGION.split(". ")[0] + ".")
    save(fig, out, "neighbours")


def food_prices(out):
    d = query("""select month, food_index, general_index from marts.mart_food_prices
                 where area = 'Kenya' and month >= '2010-01-01' order by month""")
    d["month"] = pd.to_datetime(d["month"])
    base = d.iloc[0]
    d["food"] = d["food_index"] / base["food_index"] * 100
    d["general"] = d["general_index"] / base["general_index"] * 100
    fig, ax = plt.subplots(figsize=(10, 5.2))
    fig.subplots_adjust(left=0.07, right=0.85, top=0.8, bottom=0.12)
    ax.plot(d["month"], d["general"], color=GREY, linewidth=2)
    ax.plot(d["month"], d["food"], color=ORANGE, linewidth=2.4)
    last = d.iloc[-1]
    ax.text(last["month"] + pd.Timedelta(days=60), last["food"], f"Food\n{last['food']:.0f}", va="center", fontsize=10,
            fontweight="bold", color=ORANGE)
    ax.text(last["month"] + pd.Timedelta(days=60), last["general"], f"All prices\n{last['general']:.0f}", va="center",
            fontsize=10, color=INK_2)
    plain_axes(ax)
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_ylim(0, None)
    titles(fig, f"Food prices in Kenya have risen about {last['food'] / 100:.1f} times since 2010",
           f"Consumer price indices, January 2010 = 100, monthly to {last['month']:%B %Y}", CPI)
    save(fig, out, "food_prices")


def hunger(out):
    d = query("""select indicator, year, value from marts.mart_food_security where area = 'Kenya' and year >= 2010
                 and indicator in ('Undernourishment, % of people', 'Moderate or severe food insecurity, % of people',
                 'Severe food insecurity, % of people') order by indicator, year""")
    fig, ax = plt.subplots(figsize=(10, 5.2))
    fig.subplots_adjust(left=0.07, right=0.78, top=0.8, bottom=0.12)
    styles = {"Moderate or severe food insecurity, % of people": ("Moderate or severe\nfood insecurity", ORANGE, 2.4),
              "Undernourishment, % of people": ("Undernourishment", BLUE, 2.4),
              "Severe food insecurity, % of people": ("Severe food\ninsecurity", "#c4501a", 1.6)}
    nudge = {"Undernourishment, % of people": 2.5, "Severe food insecurity, % of people": -3}
    for ind, (label, color, lw) in styles.items():
        g = d[d["indicator"] == ind]
        ax.plot(g["year"], g["value"], color=color, linewidth=lw, marker="o", markersize=3.5)
        ax.text(g["year"].iloc[-1] + 0.3, g["value"].iloc[-1] + nudge.get(ind, 0), f"{label}\n{g['value'].iloc[-1]:.0f}%",
                va="center", fontsize=9, color=INK)
        ax.text(g["year"].iloc[0] - 0.2, g["value"].iloc[0], f"{g['value'].iloc[0]:.0f}%", va="center", ha="right", fontsize=9,
                color=INK_2)
    plain_axes(ax)
    ax.set_xlim(2009.2, 2024.6)
    ax.set_ylim(0, 85)
    ax.yaxis.set_major_formatter(pct)
    titles(fig, "The share of Kenyans without enough to eat has risen since the mid 2010s",
           "Share of the population, three-year averages. Food insecurity is measured from surveys from 2014 to 2016 on",
           FS)
    save(fig, out, "hunger")


def import_bill(out):
    d = query("""select year, value from marts.mart_food_security where area = 'Kenya' and year >= 2010
                 and indicator = 'Food imports, % of merchandise exports' order by year""")
    fig, ax = plt.subplots(figsize=(10, 4.8))
    fig.subplots_adjust(left=0.07, right=0.95, top=0.78, bottom=0.13)
    ax.fill_between(d["year"], d["value"], color=PALE_ORANGE, linewidth=0)
    ax.plot(d["year"], d["value"], color=ORANGE, linewidth=2.4)
    for i in (0, len(d) - 1):
        r = d.iloc[i]
        ax.text(r["year"], r["value"] + 2, f"{r['value']:.0f}%", ha="center", fontsize=10, fontweight="bold")
    plain_axes(ax)
    ax.set_ylim(0, 55)
    ax.yaxis.set_major_formatter(pct)
    titles(fig, "Food imports cost more than 40% of what Kenya earns from its exports",
           "Value of food imports as a share of the value of all merchandise exports, three-year averages", FS)
    save(fig, out, "import_bill")


CHARTS = [calorie_sources, import_share, wheat, rice, oils, dependency, drought_years, diet_shift, neighbours, food_prices,
          hunger, import_bill]


def main(out, *only):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for chart in CHARTS + EXTRA:
        if not only or chart.__name__ in only:
            chart(out)
            print(chart.__name__)


SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]


def wheat_suppliers(out):
    d = query("""select year, partner, kenya_reported_t / 1000 as kt from marts.mart_trade_partners
                 where commodity_group = 'Wheat' and kenya_reported_t > 0 and year >= 2010""")
    top = ["Russia", "Ukraine", "Argentina", "Australia", "Canada", "United States"]
    d["who"] = d["partner"].where(d["partner"].isin(top), "Everyone else")
    p = d.pivot_table(index="year", columns="who", values="kt", aggfunc="sum").fillna(0)
    years = list(range(2010, 2024))
    p = p.reindex(years)
    fig, ax = plt.subplots(figsize=(10, 5.6))
    fig.subplots_adjust(left=0.08, right=0.8, top=0.8, bottom=0.12)
    bottom = np.zeros(len(p))
    for who, color in list(zip(top, SERIES)) + [("Everyone else", GREY)]:
        v = p[who].fillna(0).values if who in p else np.zeros(len(p))
        ax.bar(p.index, v, bottom=bottom, color=color, width=0.66, label=who, edgecolor="white", linewidth=0.6)
        bottom += v
    for y in years:
        if p.loc[y].isna().all():
            ax.text(y, 60, "no report\nfrom Kenya", ha="center", fontsize=7.5, color=INK_2, rotation=90, va="bottom")
    r23 = p.loc[2023]
    ax.text(2023, r23.sum() + 40, f"Russia\n{r23['Russia'] / r23.sum():.0%}", ha="center", fontsize=9, fontweight="bold")
    plain_axes(ax)
    ax.set_xticks(years, [str(y) if y % 2 == 1 else "" for y in years])
    ax.yaxis.set_major_formatter(kt)
    ax.set_ylim(0, 2500)
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], loc="upper left", bbox_to_anchor=(1.0, 0.95), frameon=False, fontsize=9)
    titles(fig, "Russia supplied seven in ten tonnes of Kenya's imported wheat in 2023",
           "Wheat imports by supplying country, thousand tonnes, as Kenya reported them", TM)
    save(fig, out, "wheat_suppliers")


def suppliers_2023(out):
    d = query("""select commodity_group, partner, kenya_reported_t / 1000 as kt from marts.mart_trade_partners
                 where year = 2023 and kenya_reported_t > 0 and commodity_group in ('Wheat', 'Rice', 'Palm oil')""")
    fig, axes = plt.subplots(1, 3, figsize=(10, 4.8))
    fig.subplots_adjust(left=0.12, right=0.98, top=0.76, bottom=0.12, wspace=0.8)
    for ax, group in zip(axes, ["Wheat", "Rice", "Palm oil"]):
        g = d[d["commodity_group"] == group].sort_values("kt", ascending=False)
        total = g["kt"].sum()
        head = g.head(4)
        rest = pd.DataFrame({"partner": ["Everyone else"], "kt": [total - head["kt"].sum()]})
        g = pd.concat([head, rest]).iloc[::-1]
        share = g["kt"] / total * 100
        y = np.arange(len(g))
        ax.barh(y, share, color=[GREY if p == "Everyone else" else ORANGE for p in g["partner"]], height=0.62)
        for i, v in enumerate(share):
            ax.text(v + 2, i, f"{v:.0f}%", va="center", fontsize=9)
        ax.set_yticks(y, g["partner"])
        plain_axes(ax, "x")
        ax.set_xlim(0, 100)
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        ax.set_title(f"{group}\n{total / 1000:,.2f}m t" if total >= 1000 else f"{group}\n{total:,.0f}k t", loc="left",
                     fontsize=11, fontweight="bold")
    titles(fig, "Three staples, a handful of suppliers",
           "Share of Kenya's 2023 imports by supplying country, by weight", TM + " Rice in milled equivalent.")
    save(fig, out, "suppliers_2023")


def records_gap(out):
    d = query("""select year, sum(kenya_reported_t) / 1000 as kenya, sum(partner_reported_t) / 1000 as partners,
                        sum(partner_reported_t) filter (where partner = 'Russia') / 1000 as russia_reported,
                        sum(kenya_reported_t) filter (where partner = 'Russia') / 1000 as russia_kenya
                 from marts.mart_trade_partners where commodity_group = 'Wheat' and year between 2010 and 2023
                 group by year order by year""")
    fig, ax = plt.subplots(figsize=(10, 5.2))
    fig.subplots_adjust(left=0.08, right=0.82, top=0.8, bottom=0.12)
    k = d.dropna(subset=["kenya"])
    ax.plot(d["year"], d["kenya"], color=ORANGE, linewidth=2.4, marker="o", markersize=5)
    ax.plot(d["year"], d["partners"], color=INK_2, linewidth=2, marker="o", markersize=4, linestyle=(0, (4, 2)))
    ax.text(2023.25, k["kenya"].iloc[-1], f"Kenya's import\nrecords\n{k['kenya'].iloc[-1]:,.0f}k t", va="center", fontsize=9,
            color=ORANGE, fontweight="bold")
    ax.text(2023.25, d["partners"].iloc[-1], f"Suppliers' export\nrecords\n{d['partners'].iloc[-1]:,.0f}k t", va="center",
            fontsize=9, color=INK_2)
    ax.annotate("No export records from\nRussia in 2022 and 2023", (2022.5, 1000), xytext=(2017.6, 500), fontsize=9,
                color=INK_2, arrowprops=dict(arrowstyle="-", color=INK_2, linewidth=0.8))
    plain_axes(ax)
    ax.set_xlim(2009.6, 2023.4)
    ax.set_ylim(0, 2500)
    ax.yaxis.set_major_formatter(kt)
    titles(fig, "Kenya's wheat records and its suppliers' records parted when Russia's reports stopped",
           "Kenya's wheat imports as Kenya recorded them, against what supplying countries recorded as exports to Kenya",
           TM.replace(", imports as reported by Kenya", "") + " Gaps are years with no report from Kenya.")
    save(fig, out, "records_gap")


def import_spend(out):
    d = query("""select year, commodity_group, sum(kenya_reported_usd_k) / 1e3 as usd_m from marts.mart_trade_partners
                 where year between 2010 and 2023 group by 1, 2""")
    p = d.pivot(index="year", columns="commodity_group", values="usd_m").reindex(range(2010, 2024))
    order = [("Palm oil", SERIES[1]), ("Wheat", SERIES[3]), ("Rice", SERIES[0]), ("Sugar", SERIES[4]), ("Maize", SERIES[2])]
    fig, ax = plt.subplots(figsize=(10, 5.4))
    fig.subplots_adjust(left=0.08, right=0.84, top=0.8, bottom=0.12)
    bottom = np.zeros(len(p))
    for g, color in order:
        v = p[g].fillna(0).values
        ax.bar(p.index, v, bottom=bottom, color=color, width=0.66, label=g, edgecolor="white", linewidth=0.6)
        bottom += v
    for y, total in zip(p.index, bottom):
        if total > 0:
            ax.text(y, total + 30, f"${total / 1000:.1f}bn", ha="center", fontsize=8.5)
        else:
            ax.text(y, 60, "no report\nfrom Kenya", ha="center", fontsize=7.5, color=INK_2, rotation=90, va="bottom")
    plain_axes(ax)
    ax.set_xticks(list(p.index), [str(y) if y % 2 == 1 else "" for y in p.index])
    ax.yaxis.set_major_formatter(lambda v, _: f"${v / 1000:.1f}bn" if v else "0")
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], loc="upper left", bbox_to_anchor=(1.0, 0.9), frameon=False, fontsize=9)
    titles(fig, "Kenya's bill for five imported staples passed $2.4bn in 2022 and 2023",
           "Value of imports as Kenya reported them, US dollars, by commodity", TM.replace("in tonnes", "in US dollars"))
    save(fig, out, "import_spend")


EXTRA = [wheat_suppliers, suppliers_2023, records_gap, import_spend]

if __name__ == "__main__":
    main(*sys.argv[1:])
