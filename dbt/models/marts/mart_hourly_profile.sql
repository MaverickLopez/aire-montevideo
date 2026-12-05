-- Mean PM2.5 by station, year, ISO weekday and hour of day, over valid hours only.
-- Local Uruguay time (UTC-3). day_of_week: 1 = Monday ... 7 = Sunday.
with years as (
    select year, bool_and(is_complete_year) as is_complete_year
    from {{ ref('mart_daily_station') }}
    group by year
)

select
    hourly.station_name,
    year(hourly.hour_start) as year,
    years.is_complete_year,
    isodow(hourly.hour_start) as day_of_week,
    hour(hourly.hour_start) as hour_of_day,
    count(*) as n_valid_hours,
    avg(hourly.pm25_hour_mean) as pm25_mean
from {{ ref('int_pm25_hourly') }} as hourly
inner join years on years.year = year(hourly.hour_start)
where hourly.is_valid_hour
group by hourly.station_name, year(hourly.hour_start), years.is_complete_year,
    isodow(hourly.hour_start), hour(hourly.hour_start)
