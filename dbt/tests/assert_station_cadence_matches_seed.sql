{{ config(severity='warn') }}
-- Returns stations whose typical number of rows per reported hour differs from the cadence
-- in the station_cadence seed by more than 10 %; the test passes when empty.
select
    station_name,
    median(n_minutes_reported) as median_rows_per_hour,
    any_value(expected_readings_per_hour) as expected_readings_per_hour
from {{ ref('int_pm25_hourly') }}
group by station_name
having abs(median(n_minutes_reported) - any_value(expected_readings_per_hour))
    > 0.1 * any_value(expected_readings_per_hour)
