with parsed as (
    select
        trim(estacion) as station_name,
        try_cast(fecha as timestamp) as measured_at,
        pm2_5 as pm25_raw,
        try_cast(longitud as double) as longitude,
        try_cast(latitud as double) as latitude,
        source_file,
        coalesce(trim(pm2_5), '') = '' as is_missing,
        try_cast(pm2_5 as double) as pm25_parsed
    from {{ source('raw', 'pm25_minute') }}
)

select
    station_name,
    measured_at,
    date_trunc('minute', measured_at) as measured_minute,
    pm25_raw,
    case
        when pm25_parsed between {{ var('pm25_min_valid') }} and {{ var('pm25_max_valid') }}
            then pm25_parsed
    end as pm25,
    longitude,
    latitude,
    source_file,
    is_missing,
    (not is_missing and pm25_parsed is null) as is_unparseable,
    (
        pm25_parsed is not null
        and pm25_parsed not between {{ var('pm25_min_valid') }} and {{ var('pm25_max_valid') }}
    ) as is_out_of_range
from parsed
