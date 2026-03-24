-- =============================================================================
-- MART: mart_trial_goals
-- =============================================================================
-- Purpose : Tracks whether each trialling organisation has completed each of
--           the four defined trial goals. One row per organisation.
-- Grain   : One row per organization_id
--
-- TRIAL GOALS (defined from EDA + product-value logic):
--
--   Goal 1 – Core Scheduling
--     Created >= 3 shifts during the trial.
--     Rationale: Distinguishes exploratory clicks from committed setup.
--
--   Goal 2 – Mobile Engagement
--     Loaded the schedule on mobile at least once.
--     Rationale: Confirms value transferred from admin to the front-line team.
--
--   Goal 3 – Approval Workflow
--     Approved at least one shift (ready for payroll).
--     Rationale: Closes the scheduling loop; touches highest-value downstream action.
--
--   Goal 4 – Advanced Feature Adoption
--     Used at least one of: templates, punch clock, communications, absence
--     management, Xero integration, or timesheet bulk-approval.
--     Rationale: Signals platform-wide evaluation intent.
--
-- NOTE: Statistical tests showed no individual activity has a significant
--       independent effect on conversion (all p > 0.05). Goals are activation
--       hypotheses to be validated via A/B testing of onboarding nudges.
-- =============================================================================

WITH events AS (

    SELECT * FROM {{ ref('stg_trial_events') }}

),

goal_1_scheduling AS (

    SELECT
        organization_id,
        COUNT(*) AS shifts_created
    FROM events
    WHERE activity_name = 'Scheduling.Shift.Created'
    GROUP BY organization_id

),

goal_2_mobile AS (

    SELECT DISTINCT organization_id
    FROM events
    WHERE activity_name = 'Mobile.Schedule.Loaded'

),

goal_3_approval AS (

    SELECT DISTINCT organization_id
    FROM events
    WHERE activity_name = 'Scheduling.Shift.Approved'

),

goal_4_advanced AS (

    SELECT DISTINCT organization_id
    FROM events
    WHERE activity_name IN (
        'Scheduling.Template.ApplyModal.Applied',
        'PunchClock.PunchedIn',
        'Communication.Message.Created',
        'Absence.Request.Created',
        'Integration.Xero.PayrollExport.Synced',
        'Timesheets.BulkApprove.Confirmed'
    )

),

org_spine AS (

    SELECT DISTINCT
        organization_id,
        converted,
        trial_start,
        trial_end,
        trial_cohort_month
    FROM events

)

SELECT
    o.organization_id,
    o.converted,
    o.trial_start,
    o.trial_end,
    o.trial_cohort_month,

    -- Goal flags
    CASE WHEN COALESCE(g1.shifts_created, 0) >= 3 THEN TRUE ELSE FALSE END
        AS goal_1_core_scheduling_met,
    COALESCE(g1.shifts_created, 0)
        AS goal_1_shifts_created,

    CASE WHEN g2.organization_id IS NOT NULL THEN TRUE ELSE FALSE END
        AS goal_2_mobile_engagement_met,

    CASE WHEN g3.organization_id IS NOT NULL THEN TRUE ELSE FALSE END
        AS goal_3_approval_workflow_met,

    CASE WHEN g4.organization_id IS NOT NULL THEN TRUE ELSE FALSE END
        AS goal_4_advanced_feature_met,

    -- Total goals completed (0–4)
    (
        CASE WHEN COALESCE(g1.shifts_created, 0) >= 3          THEN 1 ELSE 0 END +
        CASE WHEN g2.organization_id IS NOT NULL                THEN 1 ELSE 0 END +
        CASE WHEN g3.organization_id IS NOT NULL                THEN 1 ELSE 0 END +
        CASE WHEN g4.organization_id IS NOT NULL                THEN 1 ELSE 0 END
    ) AS goals_completed

FROM org_spine o
LEFT JOIN goal_1_scheduling g1 USING (organization_id)
LEFT JOIN goal_2_mobile      g2 USING (organization_id)
LEFT JOIN goal_3_approval    g3 USING (organization_id)
LEFT JOIN goal_4_advanced    g4 USING (organization_id)
