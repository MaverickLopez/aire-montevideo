-- One row per station and date at the project coverage threshold var('coverage_pct').
-- All the daily logic lives in int_daily_by_threshold.
select
    station_name,
    date,
    year,
    n_valid_hours,
    pm25_daily_mean,
    is_valid_day,
    exceeds_who_24h,
    exceeds_uy_24h,
    exceeds_uy_24h_tolerance,
    is_complete_year
from {{ ref('int_daily_by_threshold') }}
where threshold_pct = {{ var('coverage_pct') }}
