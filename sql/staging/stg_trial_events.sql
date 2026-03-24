-- =============================================================================
-- STAGING: stg_trial_events
-- =============================================================================
-- Purpose : Clean, deduplicated, enriched event-grain table.
--           This is the single source of truth consumed by all mart models.
-- Grain   : One row per unique (organization_id, activity_name, timestamp)
-- Source  : raw.trial_events (the raw CSV loaded as-is)
-- =============================================================================

WITH source AS (

    SELECT
        organization_id,
        activity_name,
        CAST(timestamp      AS TIMESTAMP) AS event_at,
        CAST(converted      AS BOOLEAN)   AS converted,
        CAST(converted_at   AS TIMESTAMP) AS converted_at,
        CAST(trial_start    AS TIMESTAMP) AS trial_start,
        CAST(trial_end      AS TIMESTAMP) AS trial_end
    FROM raw.trial_events

),

deduplicated AS (

    -- Remove exact duplicate events (same org, same action, same moment).
    -- ~67k duplicates were identified in EDA; these are likely double-fire
    -- client events rather than genuine repeat actions.
    SELECT DISTINCT
        organization_id,
        activity_name,
        event_at,
        converted,
        converted_at,
        trial_start,
        trial_end
    FROM source

),

enriched AS (

    SELECT
        organization_id,
        activity_name,
        event_at,
        converted,
        converted_at,
        trial_start,
        trial_end,

        -- How far into the trial did this event occur?
        EXTRACT(EPOCH FROM (event_at - trial_start)) / 86400.0
            AS days_into_trial,

        -- Trial start month for cohort analyses
        DATE_TRUNC('month', trial_start)
            AS trial_cohort_month,

        -- Module-level grouping
        CASE
            WHEN activity_name LIKE 'Scheduling.%'           THEN 'scheduling'
            WHEN activity_name LIKE 'PunchClock.%'
              OR activity_name LIKE 'Break.%'                THEN 'time_tracking'
            WHEN activity_name LIKE 'Absence.%'              THEN 'absence'
            WHEN activity_name LIKE 'Timesheets.%'           THEN 'timesheets'
            WHEN activity_name LIKE 'Mobile.%'
              OR activity_name LIKE 'ShiftDetails.%'
              OR activity_name LIKE 'Shift.View.%'           THEN 'mobile_viewing'
            WHEN activity_name LIKE 'Communication.%'        THEN 'communications'
            WHEN activity_name LIKE 'Integration.%'
              OR activity_name LIKE 'Revenue.%'              THEN 'integrations'
            ELSE 'other'
        END AS activity_module

    FROM deduplicated
    -- Safety filter: discard events outside the trial window
    WHERE event_at >= trial_start
      AND event_at <= trial_end

)

SELECT * FROM enriched
