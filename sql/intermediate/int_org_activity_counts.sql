-- =============================================================
-- models/intermediate/int_org_activity_counts.sql
-- =============================================================
-- Pivots event-level data to one row per organisation.
-- Counts how many times each organisation performed each
-- activity during their trial. Used as the input to both
-- mart models.
--
-- Grain: one row per organization_id
-- =============================================================

with events as (

    select * from {{ ref('stg_trial_events') }}

),

activity_counts as (

    select
        organization_id,

        -- ── Scheduling module ─────────────────────────────────
        count_if(activity_name = 'Scheduling.Shift.Created')
            as shifts_created,

        count_if(activity_name = 'Mobile.Schedule.Loaded')
            as schedule_loaded,

        count_if(activity_name = 'Scheduling.Shift.Approved')
            as shifts_approved,

        count_if(activity_name = 'Scheduling.Shift.AssignmentChanged')
            as shift_assignments_changed,

        count_if(activity_name = 'Scheduling.Template.ApplyModal.Applied')
            as templates_applied,

        count_if(activity_name = 'Scheduling.Availability.Set')
            as availability_set,

        count_if(activity_name = 'Scheduling.ShiftSwap.Created')
            as shift_swaps_created,

        count_if(activity_name = 'Scheduling.ShiftSwap.Accepted')
            as shift_swaps_accepted,

        count_if(activity_name = 'Scheduling.ShiftHandover.Created')
            as shift_handovers_created,

        count_if(activity_name = 'Scheduling.ShiftHandover.Accepted')
            as shift_handovers_accepted,

        count_if(activity_name = 'Scheduling.OpenShiftRequest.Created')
            as open_shift_requests_created,

        count_if(activity_name = 'Scheduling.OpenShiftRequest.Approved')
            as open_shift_requests_approved,

        -- ── Mobile / shift viewing ────────────────────────────
        count_if(activity_name in ('Shift.View.Opened', 'ShiftDetails.View.Opened'))
            as shift_views,

        -- ── Absence module ────────────────────────────────────
        count_if(activity_name = 'Absence.Request.Created')
            as absence_requests_created,

        count_if(activity_name = 'Absence.Request.Approved')
            as absence_requests_approved,

        count_if(activity_name = 'Absence.Request.Rejected')
            as absence_requests_rejected,

        -- ── Time tracking / PunchClock ────────────────────────
        count_if(activity_name = 'PunchClock.PunchedIn')
            as punch_ins,

        count_if(activity_name = 'PunchClock.PunchedOut')
            as punch_outs,

        count_if(activity_name = 'Break.Activate.Started')
            as breaks_started,

        count_if(activity_name = 'Break.Activate.Finished')
            as breaks_finished,

        count_if(activity_name = 'PunchClockStartNote.Add.Completed')
            as punch_in_notes,

        count_if(activity_name = 'PunchClockEndNote.Add.Completed')
            as punch_out_notes,

        count_if(activity_name = 'PunchClock.Entry.Edited')
            as punch_entries_edited,

        -- ── Payroll / timesheets ──────────────────────────────
        count_if(activity_name = 'Timesheets.BulkApprove.Confirmed')
            as timesheets_bulk_approved,

        count_if(activity_name = 'Integration.Xero.PayrollExport.Synced')
            as xero_payroll_syncs,

        count_if(activity_name = 'Revenue.Budgets.Created')
            as budgets_created,

        -- ── Communications ────────────────────────────────────
        count_if(activity_name = 'Communication.Message.Created')
            as messages_created,

        -- ── Engagement summary metrics ────────────────────────
        count(*)                                       as total_events,
        count(distinct activity_name)                  as unique_activities_used,
        count(distinct module)                         as modules_used,
        count(distinct date_trunc('day', event_at))    as unique_active_days,
        min(event_at)                                  as first_event_at,
        max(event_at)                                  as last_event_at,

        datediff(
            'second',
            min(trial_start_at),
            max(event_at)
        ) / 86400.0                                    as days_active_span

    from events
    group by organization_id

)

select * from activity_counts
