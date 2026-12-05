-- Station-year summary of mart_daily_station. pct_* columns are fractions in [0, 1].
with who_annual as (
    select value_ugm3
    from {{ ref('air_quality_guidelines') }}
    where guideline_id = 'who_2021_annual'
),

uy_annual as (
    select value_ugm3
    from {{ ref('air_quality_guidelines') }}
    where guideline_id = 'uy_dec135_2021_annual'
),

yearly as (
    select
        station_name,
        year,
        bool_and(is_complete_year) as is_complete_year,
        count(*) as n_days,
        datediff('day', make_date(year, 1, 1), make_date(year + 1, 1, 1)) as n_days_calendar_year,
        count(*) filter (where is_valid_day) as n_valid_days,
        count(*) filter (where exceeds_who_24h) as n_exceedance_days,
        avg(pm25_daily_mean) filter (where is_valid_day) as annual_mean
    from {{ ref('mart_daily_station') }}
    group by station_name, year
),

flagged as (
    select
        *,
        is_complete_year
        and n_valid_days >= ceil(n_days_calendar_year * {{ var('annual_min_valid_days_pct') }} / 100.0)
            as is_valid_annual_mean
    from yearly
)

select
    station_name,
    year,
    is_complete_year,
    n_days,
    n_valid_days,
    n_valid_days / n_days as pct_valid_days,
    n_exceedance_days,
    n_exceedance_days / nullif(n_valid_days, 0) as pct_exceedance_of_valid_days,
    annual_mean,
    is_valid_annual_mean,
    case
        when is_valid_annual_mean then annual_mean > (select value_ugm3 from who_annual)
    end as exceeds_who_annual,
    case
        when is_valid_annual_mean then annual_mean > (select value_ugm3 from uy_annual)
    end as exceeds_uy_annual
from flagged
