-- Returns station-days whose n_valid_hours falls outside 0..24; passes when empty.
select station_name, date, n_valid_hours
from {{ ref('mart_daily_station') }}
where n_valid_hours < 0 or n_valid_hours > 24
