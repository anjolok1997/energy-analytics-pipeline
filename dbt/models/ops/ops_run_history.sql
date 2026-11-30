-- Run triage: one row per orchestrated run (Airflow DAG run), from ops_run_steps.
select
    run_id,
    dag_id,
    max(source)                                                           as source,
    min(started_at)                                                       as started_at,
    max(ended_at)                                                         as ended_at,
    case
        when sum(case when status = 'failed' then 1 else 0 end) > 0 then 'failed'
        when sum(case when status = 'skipped' then 1 else 0 end) > 0 then 'skipped (unchanged)'
        else 'success'
    end                                                                   as state,
    count(*)                                                              as steps_recorded
from {{ source('raw', 'ops_run_steps') }}
group by run_id, dag_id
