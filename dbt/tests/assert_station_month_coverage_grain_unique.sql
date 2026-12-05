-- Grain check: mart_station_month_coverage is unique on (station_name, month). Returns duplicated keys; passes when empty.
select station_name, month, count(*) as n_rows
from {{ ref('mart_station_month_coverage') }}
group by station_name, month
having count(*) > 1
