-- Valid and exceedance days per station, year and coverage threshold (seed coverage_thresholds).
-- Aggregates int_daily_by_threshold, the same daily computation behind mart_daily_station.
select
    station_name,
    year,
    bool_and(is_complete_year) as is_complete_year,
    threshold_pct,
    any_value(min_valid_readings_per_hour) as min_valid_readings_per_hour,
    any_value(min_valid_hours) as min_valid_hours,
    count(*) filter (where is_valid_day) as n_valid_days,
    count(*) filter (where exceeds_who_24h) as n_exceedance_days
from {{ ref('int_daily_by_threshold') }}
group by station_name, year, threshold_pct
