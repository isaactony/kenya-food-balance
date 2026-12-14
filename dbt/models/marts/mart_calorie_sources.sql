-- Where each area's calories come from, by food group, and how many of them FAO's balances say were imported.
-- A commodity's imported calories are its calories times its import dependency, capped at one, since a country
-- that exports more than it grows can show a ratio above one.
--
-- FAO books oil refined in Kenya from imported crude palm oil as domestic production of "Oilcrops Oil, Other".
-- imported_kcal_high counts that line as imported as well, so the two columns give a range.
with detail as (
    select b.*, coalesce(g.group_name, 'Everything else') as group_name
    from {{ ref('mart_food_balances') }} as b
    left join {{ ref('item_groups') }} as g using (item)
    where not b.is_aggregate and b.kcal_per_person is not null
)

select
    area, year, group_name,
    sum(kcal_per_person) as kcal_per_person,
    sum(kcal_per_person * least(coalesce(import_dependency, 0), 1)) as imported_kcal_low,
    sum(kcal_per_person * case when item = 'Oilcrops Oil, Other' then 1
                               else least(coalesce(import_dependency, 0), 1) end) as imported_kcal_high,
    sum(protein_g_per_person) as protein_g_per_person
from detail
group by area, year, group_name
