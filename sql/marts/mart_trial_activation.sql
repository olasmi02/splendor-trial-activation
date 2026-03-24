-- =============================================================================
-- MART: mart_trial_activation
-- =============================================================================
-- Purpose : Tracks which trialling organisations have achieved "Trial Activation"
--           — defined as completing ALL four trial goals.
-- Grain   : One row per organization_id
-- Upstream: mart_trial_goals
--
-- Definition of Trial Activation:
--   An organisation is "activated" when it has:
--     1. Created 3+ shifts              (experienced core scheduling)
--     2. Loaded the mobile schedule     (team saw the schedule)
--     3. Approved at least one shift    (completed the admin workflow)
--     4. Used an advanced module        (explored beyond basic scheduling)
--
-- This model is the primary source for:
--   - Activation rate reporting
--   - Onboarding intervention targeting (non-activated orgs)
--   - Cohort-level activation tracking over time
-- =============================================================================

WITH goals AS (

    SELECT * FROM {{ ref('mart_trial_goals') }}

),

activation AS (

    SELECT
        organization_id,
        converted,
        trial_start,
        trial_end,
        trial_cohort_month,

        -- Individual goal flags (passed through for transparency)
        goal_1_core_scheduling_met,
        goal_1_shifts_created,
        goal_2_mobile_engagement_met,
        goal_3_approval_workflow_met,
        goal_4_advanced_feature_met,
        goals_completed,

        -- ACTIVATION: all four goals must be true
        CASE
            WHEN goal_1_core_scheduling_met
             AND goal_2_mobile_engagement_met
             AND goal_3_approval_workflow_met
             AND goal_4_advanced_feature_met
            THEN TRUE
            ELSE FALSE
        END AS is_activated,

        -- Progress stage (useful for onboarding funnel visualisation)
        CASE
            WHEN goal_1_core_scheduling_met
             AND goal_2_mobile_engagement_met
             AND goal_3_approval_workflow_met
             AND goal_4_advanced_feature_met
            THEN '4_fully_activated'
            WHEN goals_completed = 3 THEN '3_one_goal_away'
            WHEN goals_completed = 2 THEN '2_halfway'
            WHEN goals_completed = 1 THEN '1_just_started'
            ELSE '0_not_started'
        END AS activation_stage,

        -- Which single goal is the most likely "next step" for this org
        -- (useful for personalised onboarding nudges)
        CASE
            WHEN NOT goal_1_core_scheduling_met THEN 'goal_1_core_scheduling'
            WHEN NOT goal_2_mobile_engagement_met THEN 'goal_2_mobile_engagement'
            WHEN NOT goal_3_approval_workflow_met THEN 'goal_3_approval_workflow'
            WHEN NOT goal_4_advanced_feature_met  THEN 'goal_4_advanced_feature'
            ELSE NULL  -- already activated
        END AS next_recommended_goal

    FROM goals

)

SELECT * FROM activation
