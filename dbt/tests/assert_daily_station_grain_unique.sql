-- Grain check: mart_daily_station is unique on (station_name, date). Returns duplicated keys; passes when empty.
select station_name, date, count(*) as n_rows
from {{ ref('mart_daily_station') }}
group by station_name, date
having count(*) > 1
