-- Class 7 (n/a) always comes with a reason, and only n/a rows have one.
select *
from {{ ref('mart_decoupling') }}
where (class_id = 7) <> (na_reason is not null)
