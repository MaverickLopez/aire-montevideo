-- The marts read the Uruguay Decree 135/021 values by guideline_id; a missing row would turn
-- the exceeds_uy_* flags NULL. Returns the missing ids; passes when empty.
select guideline_id
from (values ('uy_dec135_2021_24h'), ('uy_dec135_2021_24h_tolerance'), ('uy_dec135_2021_annual')) as required(guideline_id)
where guideline_id not in (
    select guideline_id from {{ ref('air_quality_guidelines') }} where value_ugm3 is not null
)
