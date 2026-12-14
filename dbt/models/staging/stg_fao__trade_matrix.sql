-- One row per reporter, partner, item, element and year, for rows where Kenya is the reporter or the partner.
-- Quantities are tonnes and values thousand US dollars.
select
    reporter_country_code::int as reporter_code,
    reporter_countries as reporter,
    partner_country_code::int as partner_code,
    partner_countries as partner,
    item_code,
    item,
    element,
    year::int as year,
    unit,
    value::numeric as value,
    flag
from {{ source('raw', 'trade_matrix') }}
where value is not null
