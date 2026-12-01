-- Run triage: every failed or skipped step with its cause (rule-based, ingest/triage.py),
-- severity, a plain-language explanation and the next step. Feeds the Data health page.
select
    s.run_id,
    s.dag_id,
    s.source,
    s.step,
    s.try_number,
    s.started_at,
    s.ended_at,
    s.status,
    s.cause,
    s.severity,
    case s.cause
        when 'skipped_unchanged'     then 'The source file is the same as the last one that passed, so nothing was loaded.'
        when 'source_changed_format' then 'The source renamed or dropped columns the pipeline needs.'
        when 'source_unavailable'    then 'The download failed after all retries.'
        when 'stale_data'            then 'The source data is older than the freshness limit.'
        when 'finding_broken'        then 'A published finding is no longer supported by the new data.'
        when 'data_quality'          then 'New data failed one or more data tests; nothing was promoted.'
        when 'our_setup'             then 'Our own infrastructure failed (warehouse lock, connection or disk).'
        else 'Failed for a reason the rules do not recognise.'
    end                                                                   as what_happened,
    case s.cause
        when 'skipped_unchanged'     then 'Nothing to do.'
        when 'source_changed_format' then 'Map the new column names in the source module, then re-run.'
        when 'source_unavailable'    then 'Wait for the next run; check the source if it keeps failing.'
        when 'stale_data'            then 'Check whether the source has published; adjust the limit only if the release cycle changed.'
        when 'finding_broken'        then 'A person rewrites or retires the finding; the site keeps the last good version.'
        when 'data_quality'          then 'Look at the failing checks below; the dashboard keeps the last data that passed.'
        when 'our_setup'             then 'Fix the environment and re-run.'
        else 'Read the error excerpt and the task log.'
    end                                                                   as next_step,
    s.failed_checks,
    s.error_excerpt
from {{ source('raw', 'ops_run_steps') }} s
where s.status <> 'success'
