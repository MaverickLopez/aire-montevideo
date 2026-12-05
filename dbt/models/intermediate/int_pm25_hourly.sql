-- Hourly aggregation per station with the spike rule. Local Uruguay time (UTC-3).
with minutes as (
    select
        station_name,
        date_trunc('hour', measured_minute) as hour_start,
        pm25
    from {{ ref('stg_pm25_minute') }}
),

with_median as (
    select
        *,
        median(pm25) over (partition by station_name, hour_start) as hour_median
    from minutes
),

flagged as (
    select
        *,
        coalesce(
            pm25 > {{ var('spike_min_value') }} and pm25 > {{ var('spike_ratio') }} * hour_median,
            false
        ) as is_spike
    from with_median
),

hourly as (
    select
        station_name,
        hour_start,
        count(*) as n_minutes_reported,
        count(*) filter (where pm25 is not null and not is_spike) as n_valid_minutes,
        count(*) filter (where is_spike) as n_spike_minutes,
        avg(pm25) filter (where not is_spike) as pm25_hour_mean
    from flagged
    group by station_name, hour_start
),

with_expected as (
    select
        hourly.*,
        (3600 / cadence.reading_interval_seconds)::integer as expected_readings_per_hour
    from hourly
    inner join {{ ref('station_cadence') }} as cadence
        on hourly.station_name = cadence.station_name
)

select
    station_name,
    hour_start,
    n_minutes_reported,
    n_valid_minutes,
    n_spike_minutes,
    expected_readings_per_hour,
    n_valid_minutes >= {{ min_valid_readings('expected_readings_per_hour', var('coverage_pct')) }} as is_valid_hour,
    pm25_hour_mean
from with_expected
