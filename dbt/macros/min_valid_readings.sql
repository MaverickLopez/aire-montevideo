{# Minimum valid readings for an hour to count: ceil(expected readings per hour * coverage % / 100).
   The single definition of hour validity; used by int_pm25_hourly and int_daily_by_threshold. #}
{% macro min_valid_readings(expected_readings_per_hour, coverage_pct) -%}
ceil({{ expected_readings_per_hour }} * {{ coverage_pct }} / 100.0)::integer
{%- endmacro %}
