-- The FAO food security indicators used in the write-up, one row per area, indicator and year. Three-year
-- averages are dated to their middle year and keep their printed label.
select
    area, year, period_label, is_three_year_average,
    case item_code
        when '210041' then 'Undernourishment, % of people'
        when '210011' then 'Undernourished people, million'
        when '210091' then 'Moderate or severe food insecurity, % of people'
        when '210401' then 'Severe food insecurity, % of people'
        when '210081' then 'Moderately or severely food insecure people, million'
        when '21010' then 'Dietary energy supply adequacy, %'
        when '21035' then 'Cereal import dependency, %'
        when '21033' then 'Food imports, % of merchandise exports'
        when '21025' then 'Children under 5 who are stunted, %'
        when '21042' then 'Adults with obesity, %'
        when '21043' then 'Women 15 to 49 with anaemia, %'
        when '21012' then 'Calories from cereals, roots and tubers, %'
        when '21014' then 'Animal protein, g per person per day'
    end as indicator,
    item as indicator_as_published,
    value, value_text, unit, flag
from {{ ref('stg_fao__food_security') }}
where element = 'Value' and item_code in ('210041', '210011', '210091', '210401', '210081', '21010', '21035', '21033', '21025', '21042',
                    '21043', '21012', '21014')
