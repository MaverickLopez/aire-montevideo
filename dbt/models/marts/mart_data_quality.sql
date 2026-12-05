-- One row per station: counts of raw-data problems and of minutes removed by the spike rule.
with raw_counts as (
    select
        station_name,
        count(*) as n_raw_rows,
        count(*) filter (where is_missing) as n_missing,
        count(*) filter (where is_unparseable) as n_unparseable,
        count(*) filter (where is_out_of_range) as n_out_of_range
    from {{ ref('stg_pm25_readings') }}
    group by station_name
),

minute_counts as (
    select
        station_name,
        -- raw rows that share a station-minute with another row (rows without a timestamp excluded)
        sum(n_raw_rows) - count(*) as n_duplicate_rows,
        count(*) filter (where has_conflicting_values) as n_conflicting_minutes
    from {{ ref('stg_pm25_minute') }}
    group by station_name
),

hourly_counts as (
    select
        station_name,
        sum(n_spike_minutes) as n_spike_minutes,
        sum(n_valid_minutes) as n_valid_minutes
    from {{ ref('int_pm25_hourly') }}
    group by station_name
)

select
    raw_counts.station_name,
    raw_counts.n_raw_rows,
    raw_counts.n_missing,
    raw_counts.n_unparseable,
    raw_counts.n_out_of_range,
    coalesce(minute_counts.n_duplicate_rows, 0)::bigint as n_duplicate_rows,
    coalesce(minute_counts.n_conflicting_minutes, 0) as n_conflicting_minutes,
    coalesce(hourly_counts.n_spike_minutes, 0)::bigint as n_spike_minutes,
    coalesce(hourly_counts.n_valid_minutes, 0)::bigint as n_valid_minutes
from raw_counts
left join minute_counts on minute_counts.station_name = raw_counts.station_name
left join hourly_counts on hourly_counts.station_name = raw_counts.station_name
