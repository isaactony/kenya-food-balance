-- Some indicators are three-year averages labelled "2021-2023". They are dated to their middle year, and the
-- label is kept. Values such as "<2.5" are kept as text and parsed where they are plain numbers.
select
    area_code::int as area_code,
    case area_code when '215' then 'Tanzania' else area end as area,
    item_code,
    item,
    element,
    year as period_label,
    case when year ~ '^\d{4}-\d{4}$' then (left(year, 4)::int + right(year, 4)::int) / 2 else year::int end as year,
    year ~ '^\d{4}-\d{4}$' as is_three_year_average,
    unit,
    value as value_text,
    case when value ~ '^-?\d+(\.\d+)?$' then value::numeric end as value,
    flag
from {{ source('raw', 'food_security') }}
where value is not null
