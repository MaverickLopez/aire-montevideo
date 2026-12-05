-- Grain check: mart_hourly_profile is unique on (station_name, year, day_of_week, hour_of_day). Returns duplicated keys; passes when empty.
select station_name, year, day_of_week, hour_of_day, count(*) as n_rows
from {{ ref('mart_hourly_profile') }}
group by station_name, year, day_of_week, hour_of_day
having count(*) > 1
