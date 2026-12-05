-- Grain check: mart_station_year is unique on (station_name, year). Returns duplicated keys; passes when empty.
select station_name, year, count(*) as n_rows
from {{ ref('mart_station_year') }}
group by station_name, year
having count(*) > 1
