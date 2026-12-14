-- One row per area, item and year, with every element FAO publishes as its own column. Quantities are thousand
-- tonnes, per person figures are per day unless the name says per year.
select
    area_code, area, item_code, item, is_aggregate, year,
    max(value) filter (where element = 'Production') as production_kt,
    max(value) filter (where element = 'Import quantity') as imports_kt,
    max(value) filter (where element = 'Export quantity') as exports_kt,
    max(value) filter (where element = 'Stock Variation') as stock_variation_kt,
    max(value) filter (where element = 'Domestic supply quantity') as domestic_supply_kt,
    max(value) filter (where element = 'Food') as food_kt,
    max(value) filter (where element = 'Feed') as feed_kt,
    max(value) filter (where element = 'Seed') as seed_kt,
    max(value) filter (where element = 'Losses') as losses_kt,
    max(value) filter (where element = 'Processing') as processing_kt,
    max(value) filter (where element = 'Other uses (non-food)') as other_uses_kt,
    max(value) filter (where element = 'Tourist consumption') as tourist_kt,
    max(value) filter (where element = 'Residuals') as residuals_kt,
    max(value) filter (where element = 'Food supply quantity (kg/capita/yr)') as food_kg_per_person_year,
    max(value) filter (where element = 'Food supply (kcal/capita/day)') as kcal_per_person,
    max(value) filter (where element = 'Protein supply quantity (g/capita/day)') as protein_g_per_person,
    max(value) filter (where element = 'Fat supply quantity (g/capita/day)') as fat_g_per_person,
    max(value) filter (where element = 'Import dependency ratio') as fao_import_dependency_pct,
    max(value) filter (where element = 'Total Population - Both sexes') as population_thousands,
    string_agg(distinct flag, '') as flags
from {{ ref('stg_fao__food_balances') }}
group by area_code, area, item_code, item, is_aggregate, year
