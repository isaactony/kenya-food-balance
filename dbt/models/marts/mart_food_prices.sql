-- Monthly consumer price indices (2015 = 100) for food and for everything, and food inflation over twelve months.
with cpi as (
    select
        area, month,
        max(value) filter (where item = 'Consumer Prices, Food Indices (2015 = 100)') as food_index,
        max(value) filter (where item = 'Consumer Prices, General Indices (2015 = 100)') as general_index,
        max(value) filter (where item = 'Food price inflation') as food_inflation_pct
    from {{ ref('stg_fao__consumer_prices') }}
    where area in ('Kenya', 'Uganda', 'Tanzania', 'Ethiopia', 'Rwanda')
    group by area, month
)

select
    *,
    food_index / nullif(general_index, 0) as food_relative_to_general,
    100 * (general_index / nullif(lag(general_index, 12) over (partition by area order by month), 0) - 1) as general_inflation_pct
from cpi
