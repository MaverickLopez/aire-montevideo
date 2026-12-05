# Raw data profile

Profile of the raw PM2.5 snapshot (manifest cutoff 2026-12-05, 9 CSV files) as loaded
into `raw.pm25_minute` in `data/aire.duckdb` by `load_raw`. Every column is VARCHAR; an
empty `pm2_5` field is stored as NULL. All numbers below come from the DuckDB queries
shown next to them (DuckDB, run on 2026-12-05).

Several checks use this helper view, which parses `fecha` and `pm2_5` without changing
the raw table:

```sql
create temp view t as
select *,
  try_strptime(fecha, '%Y-%m-%d %H:%M:%S') as ts,
  try_cast(pm2_5 as double) as v
from raw.pm25_minute;
```

## 1. Rows per file and total

```sql
select source_file, count(*) as n_rows
from raw.pm25_minute
group by source_file
union all
select 'TOTAL', count(*) from raw.pm25_minute
order by source_file = 'TOTAL', source_file;
```

| source_file | n_rows |
|---|---|
| pm_2_5_01_2024_04_2024.csv | 424779 |
| pm_2_5_01_2025_04_2025.csv | 416705 |
| pm_2_5_01_2026_04_2026.csv | 253222 |
| pm_2_5_05_2024_08_2024.csv | 433338 |
| pm_2_5_05_2025_08_2025.csv | 283294 |
| pm_2_5_05_2026_08_2026.csv | 234903 |
| pm_2_5_09_2024_12_2024.csv | 397723 |
| pm_2_5_09_2025_12_2025.csv | 255202 |
| pm_2_5_09_2026_12_2026.csv | 184167 |
| TOTAL | 2883333 |

## 2. `fecha`: range and format

```sql
select min(fecha) as min_fecha, max(fecha) as max_fecha,
       count(*) filter (where fecha is null) as null_fecha
from raw.pm25_minute;
```

| min_fecha | max_fecha | null_fecha |
|---|---|---|
| 2024-01-01 00:00:00 | 2026-12-03 23:59:00 | 0 |

```sql
select
  count(*) filter (where try_strptime(fecha, '%Y-%m-%d %H:%M:%S') is null) as not_parsable,
  count(*) filter (where not regexp_full_match(fecha, '\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}')) as not_matching_pattern
from raw.pm25_minute;
```

| not_parsable | not_matching_pattern |
|---|---|
| 0 | 0 |

Every `fecha` is `YYYY-MM-DD HH:MM:SS`, so text order equals time order.

## 3. Stations and coordinates

```sql
select estacion, length(estacion) as len, trim(estacion) = estacion as is_trimmed,
       count(*) as n_rows, min(fecha) as first_fecha, max(fecha) as last_fecha
from raw.pm25_minute
group by estacion
order by estacion;
```

| estacion | len | is_trimmed | n_rows | first_fecha | last_fecha |
|---|---|---|---|---|---|
| Colón | 5 | True | 2770 | 2025-07-29 10:58:00 | 2025-07-31 09:18:00 |
| Curva de Maroñas | 16 | True | 1453863 | 2024-01-01 00:00:00 | 2026-12-03 23:59:00 |
| Museo Romántico | 15 | True | 699030 | 2024-01-01 00:01:18 | 2026-12-03 23:58:08 |
| Tres Cruces | 11 | True | 727670 | 2024-01-01 00:00:00 | 2025-05-29 12:26:00 |

Names that would collide after trimming, lower-casing and removing accents:

```sql
select lower(strip_accents(trim(estacion))) as normalized_name,
       count(distinct estacion) as n_raw_names
from raw.pm25_minute
group by 1
order by 1;
```

| normalized_name | n_raw_names |
|---|---|
| colon | 1 |
| curva de maronas | 1 |
| museo romantico | 1 |
| tres cruces | 1 |

```sql
select estacion, count(distinct (longitud, latitud)) as n_coord_pairs,
       min(longitud) as longitud, min(latitud) as latitud
from raw.pm25_minute
group by estacion
order by estacion;
```

| estacion | n_coord_pairs | longitud | latitud |
|---|---|---|---|
| Colón | 1 | -56.224168 | -34.798337 |
| Curva de Maroñas | 1 | -56.133249 | -34.85896 |
| Museo Romántico | 1 | -56.20693 | -34.906452 |
| Tres Cruces | 1 | -56.164671 | -34.894293 |

Four stations, each with one exact name and one coordinate pair. Tres Cruces stops on
2025-05-29; Colón covers only 2025-07-29 to 2025-07-31.

## 4. Recording frequency per station

Rows per station-hour, over the hours that have at least one row:

```sql
with h as (
  select estacion, date_trunc('hour', ts) as hour, count(*) as n
  from t where ts is not null
  group by all
)
select estacion, count(*) as hours_with_rows, median(n) as median_rows_per_hour,
       quantile_cont(n, 0.1) as p10_rows_per_hour, min(n) as min_rows, max(n) as max_rows,
       count(*) filter (where n < 45) as hours_lt_45_rows
from h group by estacion order by estacion;
```

| estacion | hours_with_rows | median_rows_per_hour | p10_rows_per_hour | min_rows | max_rows | hours_lt_45_rows |
|---|---|---|---|---|---|---|
| Colón | 48 | 60 | 60 | 2 | 60 | 2 |
| Curva de Maroñas | 24190 | 60 | 60 | 1 | 120 | 59 |
| Museo Romántico | 24686 | 28 | 27 | 1 | 45 | 24685 |
| Tres Cruces | 12155 | 60 | 60 | 1 | 61 | 14 |

Distinct minutes with a non-empty `pm2_5` per station-hour (what the 45-minute rule
counts):

```sql
with h as (
  select estacion, date_trunc('hour', ts) as hour,
         count(distinct date_trunc('minute', ts)) filter (where v is not null) as minutes_with_value
  from t where ts is not null group by all
)
select estacion, median(minutes_with_value) as median_minutes_with_value,
       max(minutes_with_value) as max_minutes_with_value,
       count(*) filter (where minutes_with_value >= 45) as hours_ge_45_minutes,
       count(*) as hours_with_rows
from h group by estacion order by estacion;
```

| estacion | median_minutes_with_value | max_minutes_with_value | hours_ge_45_minutes | hours_with_rows |
|---|---|---|---|---|
| Colón | 0 | 0 | 0 | 48 |
| Curva de Maroñas | 60 | 60 | 22961 | 24190 |
| Museo Romántico | 28 | 31 | 0 | 24686 |
| Tres Cruces | 60 | 60 | 11773 | 12155 |

Gap between consecutive distinct timestamps of a station:

```sql
with d as (
  select estacion,
         epoch(ts) - epoch(lag(ts) over (partition by estacion order by ts)) as gap_s
  from (select distinct estacion, ts from t where ts is not null)
)
select estacion, median(gap_s) as median_gap_s,
       quantile_cont(gap_s, 0.1) as p10_gap_s, quantile_cont(gap_s, 0.9) as p90_gap_s
from d where gap_s is not null group by estacion order by estacion;
```

| estacion | median_gap_s | p10_gap_s | p90_gap_s |
|---|---|---|---|
| Colón | 60 | 60 | 60 |
| Curva de Maroñas | 60 | 60 | 60 |
| Museo Romántico | 120 | 120 | 120 |
| Tres Cruces | 60 | 60 | 60 |

Most frequent gaps at Museo Romántico:

```sql
with d as (
  select epoch(ts) - epoch(lag(ts) over (order by ts)) as gap_s
  from (select distinct ts from t where estacion = 'Museo Romántico' and ts is not null)
)
select gap_s, count(*) as n from d where gap_s is not null
group by gap_s order by n desc limit 8;
```

| gap_s | n |
|---|---|
| 120 | 657334 |
| 360 | 1592 |
| 235 | 504 |
| 231 | 481 |
| 234 | 465 |
| 232 | 458 |
| 240 | 455 |
| 233 | 447 |

Seconds of the timestamps (top 5 per station, and number of distinct values):

```sql
with c as (
  select estacion, second(ts) as sec, count(*) as n
  from t where ts is not null group by all
),
s as (
  select *, row_number() over (partition by estacion order by n desc, sec) as rk,
         sum(n) over (partition by estacion) as tot
  from c
)
select estacion, sec, n, round(100.0 * n / tot, 2) as pct
from s where rk <= 5 order by estacion, rk;
```

| estacion | sec | n | pct |
|---|---|---|---|
| Colón | 0 | 2770 | 100 |
| Curva de Maroñas | 0 | 1453863 | 100 |
| Museo Romántico | 45 | 14616 | 2.09 |
| Museo Romántico | 23 | 14523 | 2.08 |
| Museo Romántico | 31 | 14278 | 2.04 |
| Museo Romántico | 39 | 14247 | 2.04 |
| Museo Romántico | 38 | 13981 | 2 |
| Tres Cruces | 0 | 727670 | 100 |

```sql
select estacion, count(distinct second(ts)) as n_distinct_seconds
from t where ts is not null group by estacion order by estacion;
```

| estacion | n_distinct_seconds |
|---|---|
| Colón | 1 |
| Curva de Maroñas | 1 |
| Museo Romántico | 60 |
| Tres Cruces | 1 |

Curva de Maroñas, Tres Cruces and Colón report once a minute at `:00`. Museo Romántico
reports every 2 minutes at arbitrary seconds, so it has at most 31 distinct minutes in
any hour.

## 5. `pm2_5` values

```sql
select estacion,
  count(*) as n_rows,
  count(*) filter (where pm2_5 is null) as empty,
  count(*) filter (where pm2_5 is not null and v is null) as not_numeric,
  count(*) filter (where pm2_5 like '%,%') as comma_decimal,
  count(*) filter (where pm2_5 like '%.%') as dot_decimal,
  count(*) filter (where v < 0) as negative,
  count(*) filter (where v = 0) as zero,
  count(*) filter (where v > 1000) as gt_1000
from t group by estacion
union all
select 'ALL', count(*), count(*) filter (where pm2_5 is null),
  count(*) filter (where pm2_5 is not null and v is null),
  count(*) filter (where pm2_5 like '%,%'), count(*) filter (where pm2_5 like '%.%'),
  count(*) filter (where v < 0), count(*) filter (where v = 0),
  count(*) filter (where v > 1000)
from t
order by estacion = 'ALL', estacion;
```

| estacion | n_rows | empty | not_numeric | comma_decimal | dot_decimal | negative | zero | gt_1000 |
|---|---|---|---|---|---|---|---|---|
| Colón | 2770 | 2770 | 0 | 0 | 0 | 0 | 0 | 0 |
| Curva de Maroñas | 1453863 | 76450 | 0 | 0 | 0 | 0 | 0 | 49 |
| Museo Romántico | 699030 | 12547 | 0 | 0 | 0 | 0 | 0 | 0 |
| Tres Cruces | 727670 | 21561 | 0 | 0 | 0 | 0 | 0 | 1 |
| ALL | 2883333 | 113328 | 0 | 0 | 0 | 0 | 0 | 50 |

Every non-empty value is an integer (no `.` and no `,`). Colón has no value at all.

```sql
select estacion, count(v) as n_valued, min(v) as min,
  quantile_cont(v, 0.5) as p50, quantile_cont(v, 0.9) as p90,
  quantile_cont(v, 0.99) as p99, quantile_cont(v, 0.999) as p99_9, max(v) as max
from t group by estacion order by estacion;
```

| estacion | n_valued | min | p50 | p90 | p99 | p99_9 | max |
|---|---|---|---|---|---|---|---|
| Colón | 0 | NULL | NULL | NULL | NULL | NULL | NULL |
| Curva de Maroñas | 1377413 | 1 | 6 | 28 | 115 | 312 | 3968 |
| Museo Romántico | 686483 | 3 | 3 | 19 | 85 | 306.518 | 643 |
| Tres Cruces | 706109 | 3 | 6 | 20 | 69 | 222 | 1101 |

(`quantile_cont` interpolates, hence the non-integer p99.9.)

## 6. Spike rule candidates

Rows with `pm2_5 > 250` and `pm2_5 > 5 ×` the median of the same station-hour (median over
non-empty values):

```sql
with sh as (
  select *, median(v) over (partition by estacion, date_trunc('hour', ts)) as hour_median
  from t where ts is not null
)
select estacion, count(v) as n_valued,
  count(*) filter (where v > 250 and v > 5 * hour_median) as spike_rows,
  round(100.0 * count(*) filter (where v > 250 and v > 5 * hour_median) / count(v), 4) as spike_pct,
  count(*) filter (where v > 250) as gt_250_rows
from sh group by estacion order by estacion;
```

| estacion | n_valued | spike_rows | spike_pct | gt_250_rows |
|---|---|---|---|---|
| Colón | 0 | 0 | NaN | 0 |
| Curva de Maroñas | 1377413 | 344 | 0.025 | 2494 |
| Museo Romántico | 686483 | 9 | 0.0013 | 1059 |
| Tres Cruces | 706109 | 24 | 0.0034 | 519 |

Largest flagged values:

```sql
with sh as (
  select *, median(v) over (partition by estacion, date_trunc('hour', ts)) as hour_median
  from t where ts is not null
)
select estacion, fecha, v, hour_median from sh
where v > 250 and v > 5 * hour_median order by v desc limit 10;
```

| estacion | fecha | v | hour_median |
|---|---|---|---|
| Curva de Maroñas | 2025-03-20 02:30:00 | 3968 | 30.5 |
| Curva de Maroñas | 2025-03-20 02:31:00 | 3104 | 30.5 |
| Curva de Maroñas | 2025-03-20 02:33:00 | 2903 | 30.5 |
| Curva de Maroñas | 2025-03-20 02:34:00 | 2499 | 30.5 |
| Curva de Maroñas | 2025-03-20 02:32:00 | 2481 | 30.5 |
| Curva de Maroñas | 2025-01-14 21:32:00 | 2007 | 28.5 |
| Curva de Maroñas | 2025-03-20 07:15:00 | 1764 | 33 |
| Curva de Maroñas | 2025-03-20 07:14:00 | 1709 | 33 |
| Curva de Maroñas | 2026-07-12 19:06:00 | 1602 | 62 |
| Curva de Maroñas | 2025-02-23 12:06:00 | 1560 | 11 |

## 7. Duplicates

Station + minute duplicates:

```sql
with g as (
  select estacion, date_trunc('minute', ts) as minute, count(*) as n,
         count(distinct pm2_5) as n_distinct_values,
         count(*) - count(pm2_5) as n_empty
  from t where ts is not null group by all
)
select estacion,
  count(*) filter (where n > 1) as dup_minutes,
  coalesce(sum(n) filter (where n > 1), 0) as rows_in_dup_minutes,
  max(n) as max_rows_per_minute,
  count(*) filter (where n > 1 and n_distinct_values > 1) as dup_minutes_distinct_values,
  count(*) filter (where n > 1 and n_distinct_values = 1 and n_empty > 0) as dup_minutes_value_and_empty
from g group by estacion order by estacion;
```

| estacion | dup_minutes | rows_in_dup_minutes | max_rows_per_minute | dup_minutes_distinct_values | dup_minutes_value_and_empty |
|---|---|---|---|---|---|
| Colón | 0 | 0 | 1 | 0 | 0 |
| Curva de Maroñas | 6998 | 13996 | 2 | 0 | 0 |
| Museo Romántico | 31 | 62 | 2 | 27 | 0 |
| Tres Cruces | 15 | 30 | 2 | 0 | 0 |

Fully identical rows (all five columns):

```sql
select count(*) - count(distinct (fecha, pm2_5, estacion, longitud, latitud)) as exact_duplicate_rows
from raw.pm25_minute;
```

| exact_duplicate_rows |
|---|
| 7015 |

Where the identical rows come from:

```sql
with g as (
  select estacion, fecha, pm2_5, longitud, latitud,
         count(*) as n, count(distinct source_file) as n_files,
         string_agg(distinct source_file, ' + ' order by source_file) as files
  from raw.pm25_minute group by estacion, fecha, pm2_5, longitud, latitud
  having count(*) > 1
)
select estacion, files, n_files, count(*) as dup_groups, sum(n - 1) as extra_rows
from g group by all order by estacion, files;
```

| estacion | files | n_files | dup_groups | extra_rows |
|---|---|---|---|---|
| Curva de Maroñas | pm_2_5_01_2024_04_2024.csv | 1 | 3 | 3 |
| Curva de Maroñas | pm_2_5_01_2025_04_2025.csv | 1 | 5 | 5 |
| Curva de Maroñas | pm_2_5_05_2024_08_2024.csv | 1 | 3 | 3 |
| Curva de Maroñas | pm_2_5_05_2025_08_2025.csv | 1 | 1 | 1 |
| Curva de Maroñas | pm_2_5_05_2026_08_2026.csv | 1 | 6983 | 6983 |
| Curva de Maroñas | pm_2_5_09_2024_12_2024.csv | 1 | 3 | 3 |
| Museo Romántico | pm_2_5_09_2024_12_2024.csv | 1 | 1 | 1 |
| Museo Romántico | pm_2_5_09_2026_12_2026.csv | 1 | 1 | 1 |
| Tres Cruces | pm_2_5_01_2024_04_2024.csv | 1 | 4 | 4 |
| Tres Cruces | pm_2_5_01_2025_04_2025.csv | 1 | 1 | 1 |
| Tres Cruces | pm_2_5_05_2024_08_2024.csv | 1 | 5 | 5 |
| Tres Cruces | pm_2_5_09_2024_12_2024.csv | 1 | 5 | 5 |

All identical rows repeat inside a single file; no row appears in two files.

## 8. Stations with data per year

```sql
select year(ts) as year, count(distinct estacion) as stations_with_data,
       count(v) as n_valued
from t where v is not null group by year order by year;
```

| year | stations_with_data | n_valued |
|---|---|---|
| 2024 | 3 | 1227340 |
| 2025 | 3 | 916451 |
| 2026 | 2 | 626214 |

```sql
select estacion, year(ts) as year, count(v) as n_valued
from t where v is not null group by all order by estacion, year;
```

| estacion | year | n_valued |
|---|---|---|
| Curva de Maroñas | 2024 | 487649 |
| Curva de Maroñas | 2025 | 489973 |
| Curva de Maroñas | 2026 | 399791 |
| Museo Romántico | 2024 | 239760 |
| Museo Romántico | 2025 | 220300 |
| Museo Romántico | 2026 | 226423 |
| Tres Cruces | 2024 | 499931 |
| Tres Cruces | 2025 | 206178 |

## 9. CI sample

`data/sample/pm25_sample.csv` holds the rows with `fecha` in
[2024-01-01, 2024-01-04) (`aire.sample.make_sample`). What that window contains:

```sql
with s as (
  select * from raw.pm25_minute
  where fecha >= '2024-01-01 00:00:00' and fecha < '2024-01-04 00:00:00'
)
select count(*) as n_rows,
  count(*) - count(pm2_5) as empty_pm2_5,
  count(*) - count(distinct (fecha, pm2_5, estacion, longitud, latitud)) as exact_duplicate_rows,
  count(*) filter (where try_cast(pm2_5 as double) > 250) as gt_250
from s;
```

| n_rows | empty_pm2_5 | exact_duplicate_rows | gt_250 |
|---|---|---|---|
| 10688 | 0 | 0 | 0 |

```sql
select min(fecha) from raw.pm25_minute where pm2_5 is null;
```

| min(fecha) |
|---|
| 2024-01-05 09:33:00 |

The sample has three stations (Curva de Maroñas, Museo Romántico, Tres Cruces) but **does
not cover** empty `pm2_5` values, duplicates or values above 250: the first empty value is
on 2024-01-05. Tests that need those cases must build them in their own fixtures.

## 10. Implications for the pipeline rules

These are observations only; no rule has been changed.

- **Hour coverage (≥ 45 minutes with data).** Curva de Maroñas and Tres Cruces report every
  60 s at `:00`, median 60 rows and 60 valued minutes per hour; 22961 of 24190 and 11773 of
  12155 hours reach 45 valued minutes. Museo Romántico reports every 120 s (median 28 rows
  per hour, at most 31 distinct valued minutes in any hour), so **0 of its 24686 hours can
  reach 45 minutes**: under the current rule the station never has a valid hour. Colón has
  no values, so it has no valid hour either.
- **Spike rule (`> 250` and `> 5 ×` station-hour median).** It flags 344 rows at Curva de
  Maroñas (0.025 % of its valued rows), 9 at Museo Romántico (0.0013 %) and 24 at Tres
  Cruces (0.0034 %), all below 0.1 %. Most values above 250 (2494, 1059 and 519 rows) are
  not flagged, i.e. their station-hour median is at least one fifth of the value.
- **Range [0, 1000].** There are no negative values and no zeros (minimums 1, 3 and 3).
  50 rows exceed 1000: 49 at Curva de Maroñas (max 3968) and 1 at Tres Cruces (max 1101).
- **Station-minute dedup.** 7044 station-minutes have 2 rows (6998 Curva de Maroñas, 31
  Museo Romántico, 15 Tres Cruces); none has more than 2. 7015 rows are exact copies of
  another row, all within one file (6983 in `pm_2_5_05_2026_08_2026.csv`). At Curva de
  Maroñas and Tres Cruces the two rows always share the same value. At Museo Romántico 27
  minutes hold two readings with different values, so the dedup needs a deterministic choice there.
