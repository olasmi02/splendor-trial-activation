-- =============================================================
-- models/staging/stg_organisations.sql
-- =============================================================
-- One row per organisation. Derived from the events table since
-- there is no separate organisations source table.
-- Captures trial metadata and conversion outcome.
--
-- Grain: one row per organization_id
-- =============================================================

with events as (

    select * from {{ ref('stg_trial_events') }}

),

org_spine as (

    select distinct
        organization_id,
        trial_start_at,
        trial_end_at,
        converted,
        converted_at

    from events

),

deduped_orgs as (

    -- If the same org appears multiple times with the same values, keep one row.
    select
        organization_id,
        min(trial_start_at) as trial_start_at,
        max(trial_end_at)   as trial_end_at,
        max(converted)      as converted,
        min(converted_at)   as converted_at       -- earliest conversion timestamp

    from org_spine
    group by organization_id

),

final as (

    select
        organization_id,
        trial_start_at,
        trial_end_at,
        converted,
        converted_at,

        -- derived: days from trial start to conversion (null if not converted)
        datediff(
            'second',
            trial_start_at,
            converted_at
        ) / 86400.0 as days_to_convert,

        -- flag: converted within the 30-day trial window
        case
            when converted = true
             and converted_at <= trial_end_at
            then true
            else false
        end as converted_within_trial

    from deduped_orgs

)

select * from final
