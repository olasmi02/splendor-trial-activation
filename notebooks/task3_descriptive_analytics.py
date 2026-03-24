# =============================================================================
# TASK 3: DESCRIPTIVE ANALYTICS & PRODUCT METRICS
# Splendor Analytics – Trial Activation Data Challenge
# =============================================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns
import warnings
warnings.filterwarnings('ignore')

plt.rcParams.update({
    'figure.facecolor': 'white',
    'axes.facecolor': '#f9f9f9',
    'axes.grid': True,
    'grid.color': '#e0e0e0',
    'font.family': 'DejaVu Sans',
    'axes.titlesize': 13,
    'axes.labelsize': 11,
})
BLUE   = '#2563EB'
AMBER  = '#F59E0B'
GREEN  = '#10B981'
SLATE  = '#94A3B8'


# =============================================================================
# LOAD & PREP
# =============================================================================

df = pd.read_csv('DA_task.csv')
for col in ['TIMESTAMP', 'CONVERTED_AT', 'TRIAL_START', 'TRIAL_END']:
    df[col] = pd.to_datetime(df[col])
df = df.drop_duplicates(subset=['ORGANIZATION_ID', 'ACTIVITY_NAME', 'TIMESTAMP'])
df['days_into_trial'] = (df['TIMESTAMP'] - df['TRIAL_START']).dt.total_seconds() / 86400

org_conv = df.groupby('ORGANIZATION_ID')['CONVERTED'].first()

org = df.groupby('ORGANIZATION_ID').agg(
    converted        = ('CONVERTED',      'first'),
    trial_start      = ('TRIAL_START',    'first'),
    converted_at     = ('CONVERTED_AT',   'first'),
    total_events     = ('ACTIVITY_NAME',  'count'),
    unique_activities= ('ACTIVITY_NAME',  'nunique'),
).reset_index()
org['days_to_convert'] = (
    (org['converted_at'] - org['trial_start']).dt.total_seconds() / 86400
)
org['trial_month'] = org['trial_start'].dt.to_period('M')


# =============================================================================
# METRIC 1: CONVERSION RATE
# =============================================================================
print("=" * 60)
print("METRIC 1: CONVERSION RATE")
print("=" * 60)

total_orgs    = len(org)
converted     = org['converted'].sum()
not_converted = total_orgs - converted
conv_rate     = converted / total_orgs

print(f"  Total trial organisations : {total_orgs}")
print(f"  Converted to paid         : {converted} ({conv_rate:.1%})")
print(f"  Did not convert           : {not_converted} ({1-conv_rate:.1%})")

# By cohort month
cohort_conv = org.groupby('trial_month').agg(
    orgs=('ORGANIZATION_ID','count'),
    converted=('converted','sum'),
    conv_rate=('converted','mean')
).round(3)
print(f"\n  Conversion by cohort month:\n{cohort_conv}")

print("""
  Interpretation:
  - The Jan and Feb cohorts converted at ~23%, while Mar dropped to ~18%.
  - This is worth monitoring — it may reflect seasonal onboarding quality,
    product changes, or simply a smaller observation window for the Mar cohort
    (some Mar trials may still be active or converting after the data cut).
""")


# =============================================================================
# METRIC 2: TIME TO CONVERSION
# =============================================================================
print("=" * 60)
print("METRIC 2: TIME TO CONVERSION")
print("=" * 60)

conv_time = org[org['converted']]['days_to_convert'].dropna()
print(f"  Median days to convert  : {conv_time.median():.1f}")
print(f"  Mean days to convert    : {conv_time.mean():.1f}")
print(f"  Min / Max               : {conv_time.min():.1f} / {conv_time.max():.1f}")
print(f"  Converted within 7 days : {(conv_time <= 7).mean():.1%}")
print(f"  Converted within 30 days: {(conv_time <= 30).mean():.1%}")
print(f"  Converted after 30 days : {(conv_time > 30).mean():.1%}")

print("""
  Interpretation:
  - The median conversion time is exactly 30 days (the trial length), which
    suggests many organisations are converting right at expiry — possibly
    prompted by trial-end notifications rather than in-product aha moments.
  - Nearly 52% convert AFTER 30 days, which is surprising. This implies some
    sales-assisted conversions or grace periods in the billing system.
  - Zero organisations converted within the first 7 days. This is a signal
    that the platform requires deliberate setup time before teams commit.
    Onboarding improvements that compress "time to first value" could pull
    conversions earlier and reduce churn risk.
""")


# =============================================================================
# METRIC 3: FEATURE ADOPTION RATES
# =============================================================================
print("=" * 60)
print("METRIC 3: FEATURE ADOPTION RATES")
print("=" * 60)

adoption = df.groupby('ACTIVITY_NAME')['ORGANIZATION_ID'].nunique().reset_index()
adoption.columns = ['activity', 'orgs']
adoption['adoption_rate'] = adoption['orgs'] / total_orgs
adoption = adoption.sort_values('adoption_rate', ascending=False)

# Add module grouping
def get_module(a):
    if a.startswith('Scheduling.'): return 'Scheduling'
    if a.startswith('PunchClock.') or a.startswith('Break.'): return 'Time Tracking'
    if a.startswith('Absence.'): return 'Absence'
    if a.startswith('Timesheets.'): return 'Timesheets'
    if a.startswith('Mobile.') or 'ShiftDetails' in a or 'Shift.View' in a: return 'Mobile'
    if a.startswith('Communication.'): return 'Communications'
    if a.startswith('Integration.') or a.startswith('Revenue.'): return 'Integrations'
    return 'Other'

adoption['module'] = adoption['activity'].apply(get_module)
print(adoption[['activity','module','orgs','adoption_rate']].to_string(index=False))

print("""
  Interpretation:
  - Scheduling.Shift.Created has 88% adoption — it's the near-universal
    entry point to the platform. Almost everyone tries scheduling.
  - Mobile.Schedule.Loaded drops to 47%. Roughly half of trials never confirm
    a team member actually *saw* the schedule — a major experience gap.
  - Shift approval (Scheduling.Shift.Approved) sits at just 21%, matching
    the conversion rate. Many trialists schedule but never close the workflow loop.
  - Communication, punch clock, and integrations all sit below 15%, indicating
    the platform is used very narrowly by most trialists. Expanding module
    adoption during the trial should be an onboarding priority.
""")


# =============================================================================
# METRIC 4: TRIAL WEEK RETENTION
# =============================================================================
print("=" * 60)
print("METRIC 4: WEEKLY TRIAL ENGAGEMENT RETENTION")
print("=" * 60)

weeks = []
for week in range(1, 5):
    lo, hi = (week - 1) * 7, week * 7
    active = df[(df['days_into_trial'] >= lo) & (df['days_into_trial'] < hi)][
        'ORGANIZATION_ID'].nunique()
    weeks.append({'week': f'Week {week}', 'active_orgs': active,
                  'pct_of_total': active / total_orgs})

week_df = pd.DataFrame(weeks)
print(week_df.to_string(index=False))

print("""
  Interpretation:
  - 96% of organisations are active in Week 1 — great initial engagement.
  - Active orgs collapse to 21% by Week 2 — a 75pp drop in a single week.
  - Weeks 3 and 4 remain stable at ~18%, suggesting the orgs who persist
    past Week 2 are committed explorers, but they represent a small minority.
  - The Week 1→2 drop is the most critical retention problem. An onboarding
    programme that gives organisations a reason to return in Week 2
    (e.g. a scheduled check-in, a shift approval prompt) could significantly
    improve activation rates.
""")


# =============================================================================
# METRIC 5: MODULE ADOPTION DEPTH
# =============================================================================
print("=" * 60)
print("METRIC 5: MODULE ADOPTION DEPTH")
print("=" * 60)

module_map = {
    'scheduling':    lambda a: a.startswith('Scheduling.'),
    'time_tracking': lambda a: a.startswith('PunchClock.') or a.startswith('Break.'),
    'mobile':        lambda a: a.startswith('Mobile.') or 'ShiftDetails' in a,
    'communications':lambda a: a.startswith('Communication.'),
    'absence':       lambda a: a.startswith('Absence.'),
    'integrations':  lambda a: a.startswith('Integration.') or a.startswith('Revenue.'),
    'timesheets':    lambda a: 'Timesheet' in a,
}

org_module = org[['ORGANIZATION_ID','converted']].copy()
acts_per_org = df.groupby('ORGANIZATION_ID')['ACTIVITY_NAME'].apply(set)

for mod, fn in module_map.items():
    org_module[mod] = org_module['ORGANIZATION_ID'].map(
        lambda oid: any(fn(a) for a in acts_per_org.get(oid, set()))
    ).astype(int)

org_module['modules_used'] = org_module[list(module_map.keys())].sum(axis=1)

module_depth = org_module.groupby('modules_used').agg(
    orgs=('ORGANIZATION_ID','count'),
    conv_rate=('converted','mean')
).round(3)
print(module_depth)

print("""
  Interpretation:
  - 51% of trialling orgs use only one module (essentially just scheduling).
  - The majority of trialists are depth-one users. Cross-module adoption
    is the exception, not the norm.
  - This represents the biggest expansion opportunity in onboarding: guiding
    orgs from "I use this for shift scheduling" to "I use this for scheduling,
    time tracking, and team comms."
""")


# =============================================================================
# METRIC 6: TRIAL ACTIVATION RATE
# =============================================================================
print("=" * 60)
print("METRIC 6: TRIAL ACTIVATION RATE (all 4 goals met)")
print("=" * 60)

# Recompute goals
shift_counts = df[df['ACTIVITY_NAME']=='Scheduling.Shift.Created'].groupby('ORGANIZATION_ID').size()
goal1 = set(shift_counts[shift_counts >= 3].index)
goal2 = set(df[df['ACTIVITY_NAME']=='Mobile.Schedule.Loaded']['ORGANIZATION_ID'])
goal3 = set(df[df['ACTIVITY_NAME']=='Scheduling.Shift.Approved']['ORGANIZATION_ID'])
advanced = ['Scheduling.Template.ApplyModal.Applied','PunchClock.PunchedIn',
            'Communication.Message.Created','Absence.Request.Created',
            'Integration.Xero.PayrollExport.Synced','Timesheets.BulkApprove.Confirmed']
goal4 = set(df[df['ACTIVITY_NAME'].isin(advanced)]['ORGANIZATION_ID'])
activated = goal1 & goal2 & goal3 & goal4
all_orgs = set(org_conv.index)

print(f"  Goal 1 (3+ shifts created)   : {len(goal1)} orgs ({len(goal1)/total_orgs:.1%})")
print(f"  Goal 2 (mobile view)         : {len(goal2)} orgs ({len(goal2)/total_orgs:.1%})")
print(f"  Goal 3 (shift approved)      : {len(goal3)} orgs ({len(goal3)/total_orgs:.1%})")
print(f"  Goal 4 (advanced feature)    : {len(goal4)} orgs ({len(goal4)/total_orgs:.1%})")
print(f"\n  ACTIVATED (all 4 goals)      : {len(activated)} orgs ({len(activated)/total_orgs:.1%})")
print(f"  Conv rate of activated orgs  : {org_conv[list(activated)].mean():.1%}")
print(f"  Conv rate overall            : {org_conv.mean():.1%}")

# Goals by cohort
org_with_goals = org[['ORGANIZATION_ID','trial_month','converted']].copy()
org_with_goals['g1'] = org_with_goals['ORGANIZATION_ID'].isin(goal1).astype(int)
org_with_goals['g2'] = org_with_goals['ORGANIZATION_ID'].isin(goal2).astype(int)
org_with_goals['g3'] = org_with_goals['ORGANIZATION_ID'].isin(goal3).astype(int)
org_with_goals['g4'] = org_with_goals['ORGANIZATION_ID'].isin(goal4).astype(int)
org_with_goals['activated'] = org_with_goals['ORGANIZATION_ID'].isin(activated).astype(int)

print("\n  Activation by cohort month:")
print(org_with_goals.groupby('trial_month').agg(
    orgs=('ORGANIZATION_ID','count'),
    act_rate=('activated','mean'),
    g1_rate=('g1','mean'), g2_rate=('g2','mean'),
    g3_rate=('g3','mean'), g4_rate=('g4','mean'),
).round(3))


# =============================================================================
# FIGURES
# =============================================================================

# ── Figure 7: Feature adoption bar chart ──────────────────────────────────
fig, ax = plt.subplots(figsize=(10, 6))
top_acts = adoption.head(15)
colors = [BLUE if r >= 0.1 else SLATE for r in top_acts['adoption_rate']]
ax.barh(top_acts['activity'], top_acts['adoption_rate'], color=colors)
ax.xaxis.set_major_formatter(mtick.PercentFormatter(1.0))
ax.axvline(0.1, color=AMBER, linestyle='--', linewidth=1.5, label='10% adoption threshold')
ax.set_title('Figure 7 – Feature Adoption Rates (Top 15 Activities)', fontsize=13, fontweight='bold')
ax.set_xlabel('% of Trialling Organisations')
ax.legend()
plt.tight_layout()
plt.savefig('outputs/fig7_feature_adoption.png', dpi=150, bbox_inches='tight')
plt.show()
print("Saved: outputs/fig7_feature_adoption.png")


# ── Figure 8: Module depth distribution ───────────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(13, 4))
fig.suptitle('Figure 8 – Module Adoption Depth', fontsize=13, fontweight='bold')

ax = axes[0]
mod_dist = org_module['modules_used'].value_counts().sort_index()
ax.bar(mod_dist.index, mod_dist.values, color=BLUE, edgecolor='white')
ax.set_title('Distribution: # Modules Used per Org')
ax.set_xlabel('Number of Modules Used')
ax.set_ylabel('Number of Organisations')
for x, y in zip(mod_dist.index, mod_dist.values):
    ax.text(x, y + 3, str(y), ha='center', fontsize=9)

ax = axes[1]
mod_conv = org_module.groupby('modules_used')['converted'].mean()
ax.plot(mod_conv.index, mod_conv.values, marker='o', color=BLUE, linewidth=2)
ax.axhline(org_conv.mean(), color=AMBER, linestyle='--', linewidth=1.5,
           label=f'Baseline: {org_conv.mean():.1%}')
ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
ax.set_title('Conversion Rate by # Modules Used')
ax.set_xlabel('Number of Modules Used')
ax.set_ylabel('Conversion Rate')
ax.legend()

plt.tight_layout()
plt.savefig('outputs/fig8_module_depth.png', dpi=150, bbox_inches='tight')
plt.show()
print("Saved: outputs/fig8_module_depth.png")


# ── Figure 9: Activation funnel ───────────────────────────────────────────
fig, ax = plt.subplots(figsize=(10, 5))

labels   = ['All Trialists', 'G1: 3+ Shifts', 'G2: Mobile View',
            'G3: Shift Approved', 'G4: Advanced Feature', 'Fully Activated']
values   = [total_orgs, len(goal1), len(goal2), len(goal3), len(goal4), len(activated)]
pcts     = [v/total_orgs for v in values]
bar_colors = [BLUE]*5 + [AMBER]

bars = ax.bar(labels, values, color=bar_colors, edgecolor='white', width=0.65)
ax.set_title('Figure 9 – Trial Activation Funnel', fontsize=13, fontweight='bold')
ax.set_ylabel('Number of Organisations')
ax.set_xlabel('Trial Goal / Stage')
for bar, v, p in zip(bars, values, pcts):
    ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+8,
            f'{v}\n({p:.0%})', ha='center', fontsize=9)
plt.xticks(rotation=15, ha='right')
plt.tight_layout()
plt.savefig('outputs/fig9_activation_funnel.png', dpi=150, bbox_inches='tight')
plt.show()
print("Saved: outputs/fig9_activation_funnel.png")


# ── Figure 10: Time-to-convert + weekly retention ─────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(13, 4))
fig.suptitle('Figure 10 – Conversion Timing & Engagement Retention', fontsize=13, fontweight='bold')

ax = axes[0]
ax.hist(conv_time, bins=25, color=BLUE, edgecolor='white')
ax.axvline(30, color=AMBER, linestyle='--', linewidth=2, label='30d trial end')
ax.axvline(conv_time.median(), color=GREEN, linestyle='--', linewidth=2,
           label=f'Median: {conv_time.median():.0f}d')
ax.set_title('Days to Convert')
ax.set_xlabel('Days from Trial Start')
ax.set_ylabel('Organisations')
ax.legend()

ax = axes[1]
week_df = pd.DataFrame(weeks)
bars = ax.bar(week_df['week'], week_df['pct_of_total'],
              color=[BLUE, SLATE, SLATE, SLATE], edgecolor='white', width=0.6)
ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
ax.set_title('% of Orgs Active Each Trial Week')
ax.set_xlabel('Trial Week')
ax.set_ylabel('% Active')
for bar, val in zip(bars, week_df['pct_of_total']):
    ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.01,
            f'{val:.0%}', ha='center', fontsize=10)

plt.tight_layout()
plt.savefig('outputs/fig10_timing_and_retention.png', dpi=150, bbox_inches='tight')
plt.show()
print("Saved: outputs/fig10_timing_and_retention.png")


# =============================================================================
# RECOMMENDATIONS
# =============================================================================
print("\n" + "=" * 60)
print("RECOMMENDATIONS FOR THE PRODUCT TEAM")
print("=" * 60)
print("""
1. FIX THE WEEK 1→2 CLIFF  [HIGHEST PRIORITY]
   95% of orgs are active in Week 1, but only 21% return in Week 2.
   This is the single biggest attrition point in the trial.
   → Introduce a structured Day 7 check-in (email + in-app prompt)
     asking the admin to share the schedule with their team.
   → This directly drives Goal 2 (Mobile Engagement), the goal with
     the widest gap between current completion (47%) and potential.

2. GUIDE ADMINS TO CLOSE THE SCHEDULING LOOP
   Only 21% of orgs ever approve a shift. This means 79% of trials
   end without the admin ever experiencing the payroll workflow — the
   platform's highest-value feature.
   → Add a "Your schedule is ready — approve shifts for payroll" prompt
     after an org has created 5+ shifts without approval.
   → This is Goal 3 and the single biggest functional gap.

3. INTRODUCE CROSS-MODULE DISCOVERY
   51% of trialists use only one module. The platform's value proposition
   is a fully integrated workforce tool, but most trialists only see the
   scheduling layer.
   → At Day 10, surface personalised feature spotlights based on org
     activity (e.g. if they've approved shifts, suggest PunchClock;
     if they have a large team, highlight Communications).

4. INVESTIGATE LATE CONVERSIONS
   52% of conversions happen after the 30-day trial window. This suggests
   either sales-assisted conversions or billing grace periods are doing
   heavy lifting. If the product team wants to improve self-serve
   conversion, understanding *why* people wait is essential.
   → Survey a sample of late converters: was the trial too short?
     Was there a procurement delay? Was sales involvement needed?

5. MONITOR THE MARCH COHORT CLOSELY
   The Jan/Feb cohorts converted at ~23%; the March cohort at 18%.
   This could reflect a smaller observation window (some March trials
   may not have resolved yet) or a genuine degradation.
   → Do not act on this until Q2 data is available to confirm the trend.
""")

print("Task 3 complete. All figures saved to outputs/")
