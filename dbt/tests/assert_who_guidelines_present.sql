-- The marts read the WHO 2021 values by guideline_id; a missing row would turn every
-- exceedance flag NULL. Returns the missing ids; passes when empty.
select guideline_id
from (values ('who_2021_24h'), ('who_2021_annual')) as required(guideline_id)
where guideline_id not in (
    select guideline_id from {{ ref('air_quality_guidelines') }} where value_ugm3 is not null
)
