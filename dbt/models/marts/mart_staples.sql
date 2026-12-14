-- Kenya's main staples year by year, with the change since 2010.
with s as (
    select b.*, g.group_name
    from {{ ref('mart_food_balances') }} as b
    join {{ ref('item_groups') }} as g using (item)
    where g.is_staple and b.area = 'Kenya'
)

select
    s.*,
    s.imports_kt - first_value(s.imports_kt) over (partition by item order by year) as imports_change_since_2010_kt,
    s.food_kg_per_person_year - first_value(s.food_kg_per_person_year) over (partition by item order by year) as food_kg_change_since_2010
from s
