-- Returns the station-minutes that appear more than once; the test passes when empty.
select station_name, measured_minute, count(*) as n_rows
from {{ ref('stg_pm25_minute') }}
group by station_name, measured_minute
having count(*) > 1
