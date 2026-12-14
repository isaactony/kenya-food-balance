-- Kenya's imports of the main staples by supplying country and year, as Kenya reported them and as each supplier
-- reported its exports to Kenya. Rice uses FAO's total line in milled equivalent (item 30), which already holds
-- milled and broken rice, so they are not added again.
with t as (
    select s.*, i.commodity_group
    from {{ ref('stg_fao__trade_matrix') }} as s
    join {{ ref('trade_items') }} as i on i.item_code::text = s.item_code
),

kenya as (
    select commodity_group, partner_code as country_code, partner as country, year,
           sum(value) filter (where element = 'Import quantity') as kenya_reported_t,
           sum(value) filter (where element = 'Import value') as kenya_reported_usd_k
    from t where reporter_code = 114 and partner_code <> 114
    group by 1, 2, 3, 4
),

suppliers as (
    select commodity_group, reporter_code as country_code, reporter as country, year,
           sum(value) filter (where element = 'Export quantity') as partner_reported_t
    from t where partner_code = 114 and reporter_code <> 114
    group by 1, 2, 3, 4
)

select
    commodity_group,
    case country
        when 'Russian Federation' then 'Russia'
        when 'United States of America' then 'United States'
        when 'United Republic of Tanzania' then 'Tanzania'
        when 'United Arab Emirates' then 'UAE'
        when 'Viet Nam' then 'Vietnam'
        when 'Netherlands (Kingdom of the)' then 'Netherlands'
        when 'China, mainland' then 'China'
        when 'United Kingdom of Great Britain and Northern Ireland' then 'United Kingdom'
        when 'Republic of Korea' then 'South Korea'
        when 'Türkiye' then 'Turkey'
        else country end as partner,
    year,
    kenya_reported_t,
    kenya_reported_usd_k,
    partner_reported_t
from kenya as k
full join suppliers as s using (commodity_group, country_code, country, year)
