-- Grain check: int_daily_by_threshold is unique on (station_name, date, threshold_pct). Returns duplicated keys; passes when empty.
select station_name, date, threshold_pct, count(*) as n_rows
from {{ ref('int_daily_by_threshold') }}
group by station_name, date, threshold_pct
having count(*) > 1
