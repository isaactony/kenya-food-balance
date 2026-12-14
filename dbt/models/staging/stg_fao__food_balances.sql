-- One row per area, item, element and year. FAO codes items of 2900 and above as aggregates (Grand Total,
-- Cereals, Vegetable Oils and so on), which overlap the detailed items, so the flag keeps them apart.
select
    area_code::int as area_code,
    case area_code when '215' then 'Tanzania' else area end as area,
    item_code::int as item_code,
    case when item_code in ('2949', '2948', '2928') then item || ' (group)' else item end as item,
    item_code::int >= 2900 as is_aggregate,
    element_code::int as element_code,
    element,
    year::int as year,
    unit,
    value::numeric as value,
    flag
from {{ source('raw', 'food_balances') }}
where value is not null
