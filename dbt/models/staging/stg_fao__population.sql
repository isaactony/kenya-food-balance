select
    area_code::int as area_code,
    case area_code when '215' then 'Tanzania' else area end as area,
    element,
    year::int as year,
    unit,
    value::numeric as value,
    flag
from {{ source('raw', 'population') }}
where value is not null
