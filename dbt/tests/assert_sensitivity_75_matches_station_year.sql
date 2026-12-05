-- The sensitivity row at the project threshold (var coverage_pct, 75) must give the same
-- valid and exceedance days as mart_station_year. Returns mismatching rows; passes when empty.
-- EXCEPT ALL (not EXCEPT) so duplicated rows on either side are caught too.
with sensitivity as (
    select station_name, year, is_complete_year, n_valid_days, n_exceedance_days
    from {{ ref('mart_exceedance_sensitivity') }}
    where threshold_pct = {{ var('coverage_pct') }}
),

station_year as (
    select station_name, year, is_complete_year, n_valid_days, n_exceedance_days
    from {{ ref('mart_station_year') }}
)

(select 'only_in_sensitivity' as side, * from (select * from sensitivity except all select * from station_year))
union all
(select 'only_in_station_year' as side, * from (select * from station_year except all select * from sensitivity))
