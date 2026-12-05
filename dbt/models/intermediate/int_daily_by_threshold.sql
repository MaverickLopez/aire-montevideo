-- Daily validity per station, date and coverage threshold (seed coverage_thresholds).
-- The single place where hour validity, day validity and the 24-h exceedance are computed;
-- mart_daily_station and mart_exceedance_sensitivity only select and aggregate it.
-- Calendar: every station x every date from the first to the last date of int_pm25_hourly
-- (all stations together). Gaps are never filled. Dates are local Uruguay time (UTC-3).
with hourly as (
    select * from {{ ref('int_pm25_hourly') }}
),

who_24h as (
    select value_ugm3
    from {{ ref('air_quality_guidelines') }}
    where guideline_id = 'who_2021_24h'
),

uy_24h as (
    select value_ugm3
    from {{ ref('air_quality_guidelines') }}
    where guideline_id = 'uy_dec135_2021_24h'
),

uy_24h_tolerance as (
    -- Decreto 135/021 art. 4, Tabla 2: 38 ug/m3 "no se podra exceder ... en 30 dias al ano"
    select value_ugm3
    from {{ ref('air_quality_guidelines') }}
    where guideline_id = 'uy_dec135_2021_24h_tolerance'
),

bounds as (
    select
        min(hour_start)::date as first_date,
        max(hour_start)::date as last_date,
        max(hour_start) as last_hour_start
    from hourly
),

calendar as (
    select unnest(generate_series(first_date, last_date, interval 1 day))::date as date
    from bounds
),

stations as (
    -- expected_readings_per_hour comes from seed station_cadence, so it is constant per station
    select station_name, any_value(expected_readings_per_hour) as expected_readings_per_hour
    from hourly
    group by station_name
),

grid as (
    select
        stations.station_name,
        calendar.date,
        thresholds.threshold_pct,
        {{ min_valid_readings('stations.expected_readings_per_hour', 'thresholds.threshold_pct') }}
            as min_valid_readings_per_hour,
        ceil(24 * thresholds.threshold_pct / 100.0)::integer as min_valid_hours
    from stations
    cross join calendar
    cross join {{ ref('coverage_thresholds') }} as thresholds
),

valid_hours as (
    select
        grid.station_name,
        grid.date,
        grid.threshold_pct,
        count(*) as n_valid_hours,
        avg(hourly.pm25_hour_mean) as pm25_daily_mean
    from grid
    inner join hourly
        on hourly.station_name = grid.station_name
        and hourly.hour_start::date = grid.date
        and hourly.n_valid_minutes >= grid.min_valid_readings_per_hour
    group by grid.station_name, grid.date, grid.threshold_pct
),

daily as (
    select
        grid.station_name,
        grid.date,
        year(grid.date) as year,
        grid.threshold_pct,
        grid.min_valid_readings_per_hour,
        grid.min_valid_hours,
        coalesce(valid_hours.n_valid_hours, 0) as n_valid_hours,
        valid_hours.pm25_daily_mean,
        coalesce(valid_hours.n_valid_hours, 0) >= grid.min_valid_hours as is_valid_day
    from grid
    left join valid_hours
        on valid_hours.station_name = grid.station_name
        and valid_hours.date = grid.date
        and valid_hours.threshold_pct = grid.threshold_pct
)

select
    daily.*,
    case
        when daily.is_valid_day then daily.pm25_daily_mean > (select value_ugm3 from who_24h)
    end as exceeds_who_24h,
    case
        when daily.is_valid_day then daily.pm25_daily_mean > (select value_ugm3 from uy_24h)
    end as exceeds_uy_24h,
    case
        when daily.is_valid_day then daily.pm25_daily_mean > (select value_ugm3 from uy_24h_tolerance)
    end as exceeds_uy_24h_tolerance,
    -- a year is complete only when the dataset reaches both its first and last hour
    bounds.first_date <= make_date(daily.year, 1, 1)
        and bounds.last_hour_start >= make_timestamp(daily.year, 12, 31, 23, 0, 0) as is_complete_year
from daily
cross join bounds
