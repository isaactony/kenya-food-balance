-- Each area's calories per person and the share FAO's balances say came from imports, by year.
select
    area, year,
    sum(kcal_per_person) as kcal_per_person,
    sum(imported_kcal_low) as imported_kcal_low,
    sum(imported_kcal_high) as imported_kcal_high,
    sum(imported_kcal_low) / nullif(sum(kcal_per_person), 0) as import_share_low,
    sum(imported_kcal_high) / nullif(sum(kcal_per_person), 0) as import_share_high
from {{ ref('mart_calorie_sources') }}
group by area, year
