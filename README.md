# Splendor Analytics – Trial Activation Data Challenge

**Prize:** ₦100,000 | **Host:** Splendor Analytics

---

## Overview

This repository contains a full solution to the Splendor Analytics Trial Activation Data Challenge. The goal was to define what "Trial Activation" means for a workforce management SaaS platform, build the SQL infrastructure to track it at scale, and surface actionable product insights from the trial behavioural data.

---

## Repository Structure

```
splendor_solution/
├── notebooks/
│   ├── task1_eda_and_conversion_analysis.py   # Task 1: EDA, conversion drivers, goal definition
│   └── task3_descriptive_analytics.py         # Task 3: Product metrics + recommendations
├── sql/
│   ├── staging/
│   │   ├── stg_trial_events.sql               # Deduplicated, enriched event-grain table
│   │   └── stg_organisations.sql              # One row per org – trial metadata
│   ├── intermediate/
│   │   └── int_org_activity_counts.sql        # Activity counts pivoted to org grain
│   └── marts/
│       ├── mart_trial_goals.sql               # Goal completion flags per org
│       └── mart_trial_activation.sql          # Activation status + stage per org
├── requirements.txt
└── README.md
```

---

## Setup

```bash
pip install -r requirements.txt

# Place the dataset in the same directory you run the scripts from
cp /path/to/DA_task.csv .
```

---

## Running the Analysis

```bash
# Task 1: EDA, conversion driver analysis, and trial goal definition
python notebooks/task1_eda_and_conversion_analysis.py

# Task 3: Descriptive analytics and product metrics dashboard
python notebooks/task3_descriptive_analytics.py
```

Both scripts print all metrics to stdout and save charts as PNG files in the working directory.

---

## SQL Models (Task 2)

SQL is written in dbt-compatible style using `{{ ref() }}` and `{{ source() }}` syntax. The lineage is:

```
raw.trial_events
    └── stg_trial_events
            ├── stg_organisations
            └── int_org_activity_counts
                    ├── mart_trial_goals
                    └── mart_trial_activation
```

| Model | Layer | Grain | Purpose |
|---|---|---|---|
| `stg_trial_events` | Staging | 1 row per event | Clean, deduplicated, adds trial_day + module |
| `stg_organisations` | Staging | 1 row per org | Trial metadata, conversion outcome |
| `int_org_activity_counts` | Intermediate | 1 row per org | All activity counts pivoted |
| `mart_trial_goals` | Marts | 1 row per org | Goal completion flags (G1–G4) |
| `mart_trial_activation` | Marts | 1 row per org | Activation status, stage, next recommended goal |

**To run without dbt**, replace `{{ ref('model_name') }}` with your table name or CTE. Compatible with PostgreSQL, BigQuery, Snowflake, and DuckDB.

---

## Key Findings

### Dataset
- **966** trialling organisations | **170,526** raw events → **102,895** after deduplication (68k exact duplicates removed)
- Overall conversion rate: **21.3%** (206 of 966 orgs)
- Trial cohorts: January – March 2024

### Honest Finding on Conversion Drivers
No individual in-app activity predicts conversion with statistical significance (all chi-square p-values > 0.05). Both Random Forest and Gradient Boosting models produce a cross-validated ROC-AUC of ~0.48 — barely above chance. Conversion is likely driven by external factors such as pricing conversations, sales outreach, or org size. This is an important honest finding: the product team should instrument external signals to build a useful predictive model.

### Trial Goals (product-value grounded)

Goals are defined based on product-value logic — representing a genuine experience of the platform's core workflow — not purely on conversion prediction (which the data shows is unreliable from behaviour alone).

| Goal | Definition | Completion Rate |
|---|---|---|
| G1 – Scheduling Adopted | Created ≥ 3 shifts | 58.3% |
| G2 – Team Engaged | Mobile schedule loaded ≥ 3 times | 36.0% |
| G3 – Approval Workflow | Approved ≥ 1 shift | 20.7% |
| G4 – Time Tracking | Used PunchClock ≥ 1 time | 21.8% |
| **Fully Activated** | **All 4 goals met** | **10.5%** |

### Top Product Recommendations

1. **52% of conversions happen after the trial expires.** The "trial" is effectively a 60-day window for many orgs. Extend re-engagement sequences to day 45, not just before day 30.
2. **67% of orgs go inactive within 3 days.** A more guided Day 1 onboarding checklist (e.g. "create your first shift, invite your team, approve it") could significantly reduce early dropout.
3. **Only 47% of orgs load the mobile schedule.** This requires employees — not just the admin — to download the app. Add an explicit "invite your team" prompt in the onboarding flow.
4. **Only 21% of orgs ever approve a shift.** Without this, orgs have not experienced the payroll value. Add a contextual nudge when an org has 3+ shifts but zero approvals after day 7.
5. **March 2024 cohort converts at 18.2% vs ~23% for Jan/Feb.** Investigate whether a pricing change, product issue, or different acquisition channel drove this drop.

---

## Requirements

See `requirements.txt`. Python 3.9+ recommended.
