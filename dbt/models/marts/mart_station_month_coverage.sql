-- Coverage per station and calendar month over the global data range (like the daily calendar),
-- so months without data show 0. pct_valid_hours is a fraction: valid hours / (in-range days of the month * 24),
-- so a partial first or last month of the dataset is not diluted by dates that are outside the data.
with daily as (
    select station_name, date, is_valid_day
    from {{ ref('mart_daily_station') }}
),

months as (
    select unnest(generate_series(
        date_trunc('month', min(date))::date,
        date_trunc('month', max(date))::date,
        interval 1 month
    ))::date as month
    from daily
),

stations as (
    select distinct station_name from daily
),

day_counts as (
    select
        station_name,
        date_trunc('month', date)::date as month,
        count(*) as n_days,
        count(*) filter (where is_valid_day) as n_valid_days
    from daily
    group by station_name, date_trunc('month', date)::date
),

hour_counts as (
    select
        station_name,
        date_trunc('month', hour_start)::date as month,
        count(*) as n_valid_hours
    from {{ ref('int_pm25_hourly') }}
    where is_valid_hour
    group by station_name, date_trunc('month', hour_start)::date
)

select
    stations.station_name,
    months.month,
    coalesce(day_counts.n_days, 0) as n_days,
    coalesce(day_counts.n_valid_days, 0) as n_valid_days,
    coalesce(hour_counts.n_valid_hours, 0)
        / (day_counts.n_days * 24) as pct_valid_hours
from stations
cross join months
left join day_counts
    on day_counts.station_name = stations.station_name and day_counts.month = months.month
left join hour_counts
    on hour_counts.station_name = stations.station_name and hour_counts.month = months.month
