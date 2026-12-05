-- mart_daily_station keeps the rows of int_daily_by_threshold at var('coverage_pct'); if that
-- value is not a row of seed coverage_thresholds the mart would be silently empty.
-- Returns the missing value; passes when empty.
select {{ var('coverage_pct') }} as coverage_pct
where not exists (
    select 1
    from {{ ref('coverage_thresholds') }}
    where threshold_pct = {{ var('coverage_pct') }}
)
