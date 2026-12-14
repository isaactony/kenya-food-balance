select
    area_code::int as area_code,
    case area_code when '215' then 'Tanzania' else area end as area,
    item,
    make_date(year::int, months_code::int - 7000, 1) as month,
    value::numeric as value,
    flag
from {{ source('raw', 'consumer_prices') }}
where value is not null and months_code ~ '^70(0[1-9]|1[0-2])$'
