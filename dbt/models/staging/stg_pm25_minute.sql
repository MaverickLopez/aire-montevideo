select
    station_name,
    measured_minute,
    avg(pm25) as pm25,
    count(*) as n_raw_rows,
    count(distinct pm25) > 1 as has_conflicting_values
from {{ ref('stg_pm25_readings') }}
where measured_minute is not null
group by station_name, measured_minute
