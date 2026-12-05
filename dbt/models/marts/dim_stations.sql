-- One row per station. latitude/longitude = the most frequent coordinate pair
-- (ties broken by the smallest latitude, then longitude).
with readings as (
    select station_name, measured_at, latitude, longitude
    from {{ ref('stg_pm25_readings') }}
),

pair_counts as (
    select station_name, latitude, longitude, count(*) as n_rows
    from readings
    where latitude is not null and longitude is not null
    group by station_name, latitude, longitude
),

modal_pair as (
    select
        station_name,
        arg_min(latitude, (-n_rows, latitude, longitude)) as latitude,
        arg_min(longitude, (-n_rows, latitude, longitude)) as longitude,
        count(*) as n_distinct_coordinates
    from pair_counts
    group by station_name
),

span as (
    select
        station_name,
        min(measured_at) as first_measured_at,
        max(measured_at) as last_measured_at
    from readings
    group by station_name
)

select
    span.station_name,
    modal_pair.latitude,
    modal_pair.longitude,
    coalesce(modal_pair.n_distinct_coordinates, 0) as n_distinct_coordinates,
    span.first_measured_at,
    span.last_measured_at
from span
left join modal_pair on modal_pair.station_name = span.station_name
