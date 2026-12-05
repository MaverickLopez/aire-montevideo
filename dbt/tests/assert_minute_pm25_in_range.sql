-- Returns minutes whose pm25 is outside the valid range; the test passes when empty.
select station_name, measured_minute, pm25
from {{ ref('stg_pm25_minute') }}
where pm25 < {{ var('pm25_min_valid') }}
   or pm25 > {{ var('pm25_max_valid') }}
