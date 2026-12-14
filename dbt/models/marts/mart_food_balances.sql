-- Every commodity balance for Kenya, its neighbours and the regional totals, with the shares that answer how much
-- of the food is home grown. Import dependency follows FAO's definition, imports over production plus imports
-- less exports, and is left empty where that denominator is zero or negative.
with wide as (
    select * from {{ ref('int_fbs__wide') }} where item <> 'Population'
),

population as (
    select area_code, year, population_thousands from {{ ref('int_fbs__wide') }} where item = 'Population'
)

select
    w.area, w.area_code, w.item, w.item_code, w.is_aggregate, w.year,
    w.production_kt, w.imports_kt, w.exports_kt, w.stock_variation_kt, w.domestic_supply_kt,
    w.food_kt, w.feed_kt, w.seed_kt, w.losses_kt, w.processing_kt, w.other_uses_kt, w.tourist_kt, w.residuals_kt,
    w.food_kg_per_person_year, w.kcal_per_person, w.protein_g_per_person, w.fat_g_per_person,
    w.fao_import_dependency_pct,
    case when coalesce(w.production_kt, 0) + coalesce(w.imports_kt, 0) - coalesce(w.exports_kt, 0) > 0
         then coalesce(w.imports_kt, 0)
              / (coalesce(w.production_kt, 0) + coalesce(w.imports_kt, 0) - coalesce(w.exports_kt, 0)) end as import_dependency,
    case when w.domestic_supply_kt > 0 then coalesce(w.production_kt, 0) / w.domestic_supply_kt end as self_sufficiency,
    p.population_thousands,
    w.flags
from wide as w
left join population as p using (area_code, year)
