-- One row per check on FAO's figures. A check either passes, fails with a cause written down in
-- reference.known_source_issues, or fails. The tests fail the build on any failure without a cause.
with b as (
    select * from {{ ref('mart_food_balances') }} where area in ('Kenya', 'Uganda', 'Tanzania', 'Ethiopia', 'Rwanda')
),

checks as (
    -- Supply side: production, imports and exports less the stock built up give domestic supply.
    select 'supply_side_balances' as check_name, area, year, item,
           domestic_supply_kt as expected,
           coalesce(production_kt, 0) + coalesce(imports_kt, 0) - coalesce(exports_kt, 0) - coalesce(stock_variation_kt, 0) as actual,
           {{ var('balance_tolerance_kt') }} as tolerance
    from b where domestic_supply_kt is not null and not is_aggregate

    union all
    -- Use side: food, feed, seed, losses, processing, other uses, tourists and residuals give domestic supply.
    select 'use_side_balances', area, year, item, domestic_supply_kt,
           coalesce(food_kt, 0) + coalesce(feed_kt, 0) + coalesce(seed_kt, 0) + coalesce(losses_kt, 0)
             + coalesce(processing_kt, 0) + coalesce(other_uses_kt, 0) + coalesce(tourist_kt, 0) + coalesce(residuals_kt, 0),
           {{ var('balance_tolerance_kt') }}
    from b where domestic_supply_kt is not null and not is_aggregate

    union all
    -- The detailed commodities' calories add up to the grand total.
    select 'commodities_add_up_to_grand_total', b.area, b.year, 'Grand Total', g.kcal_per_person, sum(b.kcal_per_person), 2
    from b join b as g on g.area = b.area and g.year = b.year and g.item = 'Grand Total'
    where not b.is_aggregate
    group by b.area, b.year, g.kcal_per_person

    union all
    -- Food in kilograms per person follows from food in tonnes and the population.
    select 'food_per_person_matches_population', area, year, item, food_kg_per_person_year,
           food_kt * 1000 / population_thousands, greatest(0.06, 0.01 * food_kg_per_person_year)
    from b where food_kt >= 10 and food_kg_per_person_year > 0 and population_thousands > 0 and not is_aggregate

    union all
    -- The food balances' population agrees with FAO's population dataset.
    select 'population_matches_population_dataset', p.area, p.year, 'Population', o.value, p.population_thousands, 0.005 * o.value
    from (select distinct area, year, population_thousands from b) as p
    join {{ ref('stg_fao__population') }} as o
      on o.area = p.area and o.year = p.year and o.element = 'Total Population - Both sexes'

    union all
    -- Kenya's cereal import dependency worked out here, in percent, stays within two points of the ratio FAO
    -- publishes for the group. FAO's group ratios for Uganda and Rwanda, and for Kenya's vegetable oils, sit several
    -- points lower than the published quantities give, so they are left out of this check.
    select 'cereal_dependency_matches_fao', area, year, item, fao_import_dependency_pct, 100 * import_dependency, 2
    from b where area = 'Kenya' and item = 'Cereals - Excluding Beer' and fao_import_dependency_pct is not null

    union all
    -- Kenya's palm oil imports in the balance sheet equal the tonnes Kenya reported in the trade matrix.
    select 'palm_oil_imports_match_trade_records', 'Kenya', b.year, b.item, b.imports_kt, tp.kt, 1
    from b
    join (select year, sum(kenya_reported_t) / 1000 as kt from {{ ref('mart_trade_partners') }}
          where commodity_group = 'Palm oil' group by year having sum(kenya_reported_t) is not null) as tp using (year)
    where b.area = 'Kenya' and b.item = 'Palm Oil'

    union all
    -- The balance sheet carries rice as paddy: its imports equal the milled tonnes in the trade matrix divided by
    -- {{ var('rice_milling_rate') }}, the rate FAO uses for Kenya, to within one per cent.
    select 'rice_imports_match_trade_records_as_paddy', 'Kenya', b.year, b.item, b.imports_kt,
           tp.kt / {{ var('rice_milling_rate') }}, 0.01 * b.imports_kt
    from b
    join (select year, sum(kenya_reported_t) / 1000 as kt from {{ ref('mart_trade_partners') }}
          where commodity_group = 'Rice' group by year having sum(kenya_reported_t) is not null) as tp using (year)
    where b.area = 'Kenya' and b.item = 'Rice and products'
)

select
    c.*,
    abs(c.actual - c.expected) <= c.tolerance as passed,
    case when abs(c.actual - c.expected) <= c.tolerance then 'pass'
         when k.explanation is not null then 'explained'
         else 'fail' end as status,
    k.explanation
from checks as c
left join {{ ref('known_source_issues') }} as k
  on k.check_name = c.check_name and k.area = c.area and k.year::int = c.year and k.item = c.item
