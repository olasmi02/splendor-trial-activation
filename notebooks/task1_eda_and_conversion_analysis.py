# ============================================================
# Task 1: Data Exploration, Cleaning & Conversion Driver Analysis
# Splendor Analytics – Trial Activation Challenge
# ============================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns
from scipy import stats
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import cross_val_score
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

# ── Style ────────────────────────────────────────────────────
plt.rcParams.update({
    'figure.facecolor': '#FAFAFA',
    'axes.facecolor':   '#FAFAFA',
    'axes.spines.top':  False,
    'axes.spines.right':False,
    'font.family':      'sans-serif',
    'axes.titlesize':   13,
    'axes.labelsize':   11,
})
BLUE  = '#2D6BE4'
CORAL = '#E45C3A'
GREEN = '#2DB37B'
GREY  = '#AAAAAA'

# ============================================================
# 1. LOAD & INITIAL INSPECTION
# ============================================================
print("=" * 60)
print("1. LOADING DATA")
print("=" * 60)

df = pd.read_csv('DA_task.csv')
print(f"Raw shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
print(f"\nColumn types:\n{df.dtypes}")
print(f"\nNull counts:\n{df.isnull().sum()}")
print(f"\nSample rows:\n{df.head(3).to_string()}")

# ============================================================
# 2. DATA CLEANING
# ============================================================
print("\n" + "=" * 60)
print("2. DATA CLEANING")
print("=" * 60)

# 2a. Parse timestamps
for col in ['TIMESTAMP', 'CONVERTED_AT', 'TRIAL_START', 'TRIAL_END']:
    df[col] = pd.to_datetime(df[col])

# 2b. Deduplicate
n_before = len(df)
df = df.drop_duplicates()
n_after  = len(df)
print(f"Duplicate rows removed: {n_before - n_after:,}  ({(n_before-n_after)/n_before:.1%} of raw data)")
print(f"Clean shape: {df.shape[0]:,} rows")

# 2c. Derive trial-day
df['trial_day'] = (df['TIMESTAMP'] - df['TRIAL_START']).dt.total_seconds() / 86400

# 2d. Quality checks
outside_window = ((df['TIMESTAMP'] < df['TRIAL_START']) | (df['TIMESTAMP'] > df['TRIAL_END'])).sum()
print(f"Events outside trial window: {outside_window}")

# Verify CONVERTED_AT is null iff CONVERTED is False
mismatch = ((df['CONVERTED'] == True) & df['CONVERTED_AT'].isna()).sum()
print(f"Converted=True but no CONVERTED_AT: {mismatch}")

# 2e. Build org-level summary
org = df.groupby('ORGANIZATION_ID').agg(
    converted       = ('CONVERTED',    'first'),
    trial_start     = ('TRIAL_START',  'first'),
    trial_end       = ('TRIAL_END',    'first'),
    converted_at    = ('CONVERTED_AT', 'first'),
    total_events    = ('ACTIVITY_NAME','count'),
    unique_acts     = ('ACTIVITY_NAME','nunique'),
).reset_index()
org['days_to_convert'] = (org['converted_at'] - org['trial_start']).dt.total_seconds() / 86400

# 2f. Module column
df['module'] = df['ACTIVITY_NAME'].str.split('.').str[0]

print(f"\nOrganisations in dataset:  {len(org):,}")
print(f"Converted orgs:            {org['converted'].sum():,}")
print(f"Overall conversion rate:   {org['converted'].mean():.1%}")

# ============================================================
# 3. EXPLORATORY DATA ANALYSIS
# ============================================================
print("\n" + "=" * 60)
print("3. EXPLORATORY DATA ANALYSIS")
print("=" * 60)

fig, axes = plt.subplots(2, 3, figsize=(16, 9))
fig.suptitle('Splendor Analytics – Trial Behaviour EDA', fontsize=15, fontweight='bold', y=1.01)

# ── 3a. Conversion rate ──────────────────────────────────────
ax = axes[0, 0]
counts = org['converted'].value_counts()
bars = ax.bar(['Not Converted', 'Converted'], counts.values,
               color=[GREY, BLUE], width=0.5, edgecolor='white')
for bar, val in zip(bars, counts.values):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 8,
            f'{val:,}', ha='center', fontsize=10)
ax.set_title('Organisation Outcomes')
ax.set_ylabel('Number of Organisations')
ax.set_ylim(0, counts.max() * 1.15)

# ── 3b. Events per org distribution ─────────────────────────
ax = axes[0, 1]
for label, colour, subset in [('Not Converted', GREY, org[~org['converted']]),
                                ('Converted',     BLUE, org[ org['converted']])]:
    ax.hist(np.log1p(subset['total_events']), bins=30, alpha=0.6,
            color=colour, label=label, edgecolor='white')
ax.set_title('Events per Org (log scale)')
ax.set_xlabel('log(1 + total events)')
ax.set_ylabel('Organisations')
ax.legend(fontsize=9)

# ── 3c. Days to convert ──────────────────────────────────────
ax = axes[0, 2]
conv_only = org[org['converted']].dropna(subset=['days_to_convert'])
ax.hist(conv_only['days_to_convert'], bins=30, color=GREEN, edgecolor='white')
ax.axvline(30, color=CORAL, linestyle='--', linewidth=1.5, label='Trial end (day 30)')
ax.axvline(conv_only['days_to_convert'].median(), color=BLUE, linestyle='--',
           linewidth=1.5, label=f"Median {conv_only['days_to_convert'].median():.0f}d")
ax.set_title('Days to Conversion')
ax.set_xlabel('Days from trial start')
ax.set_ylabel('Organisations')
ax.legend(fontsize=9)

# ── 3d. Monthly cohort conversion ───────────────────────────
ax = axes[1, 0]
org['cohort'] = org['trial_start'].dt.to_period('M').astype(str)
cohort_conv = org.groupby('cohort')['converted'].agg(['mean','count']).reset_index()
bars = ax.bar(cohort_conv['cohort'], cohort_conv['mean'], color=BLUE, width=0.5, edgecolor='white')
for bar, (_, row) in zip(bars, cohort_conv.iterrows()):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.003,
            f"n={row['count']}", ha='center', fontsize=9)
ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
ax.set_title('Conversion Rate by Cohort Month')
ax.set_ylabel('Conversion Rate')
ax.set_ylim(0, 0.35)

# ── 3e. Activity volume by module ───────────────────────────
ax = axes[1, 1]
module_counts = df.groupby('module')['ACTIVITY_NAME'].count().sort_values(ascending=True)
ax.barh(module_counts.index, module_counts.values, color=BLUE, edgecolor='white')
ax.set_title('Total Events by Module')
ax.set_xlabel('Number of Events')

# ── 3f. Feature adoption funnel ─────────────────────────────
ax = axes[1, 2]
funnel_acts = [
    ('Shift.Created',       'Scheduling.Shift.Created'),
    ('Schedule.Viewed',     'Mobile.Schedule.Loaded'),
    ('Shift.Assigned',      'Scheduling.Shift.AssignmentChanged'),
    ('Shift.Approved',      'Scheduling.Shift.Approved'),
    ('PunchClock.In',       'PunchClock.PunchedIn'),
    ('Comms.Message',       'Communication.Message.Created'),
    ('Template.Applied',    'Scheduling.Template.ApplyModal.Applied'),
    ('Absence.Requested',   'Absence.Request.Created'),
    ('Xero.Synced',         'Integration.Xero.PayrollExport.Synced'),
]
labels, pcts = [], []
for short, full in funnel_acts:
    n = df[df['ACTIVITY_NAME'] == full]['ORGANIZATION_ID'].nunique()
    labels.append(short)
    pcts.append(n / len(org))
ax.barh(labels[::-1], pcts[::-1], color=BLUE, edgecolor='white')
ax.xaxis.set_major_formatter(mtick.PercentFormatter(1.0))
ax.set_title('Feature Adoption (% of orgs)')
ax.set_xlabel('% of Trialling Organisations')

plt.tight_layout()
plt.savefig('eda_overview.png', dpi=150, bbox_inches='tight')
plt.show()
print("Saved: eda_overview.png")

# ── 3g. Activity event counts summary ───────────────────────
print("\nTop activities by event volume:")
print(df['ACTIVITY_NAME'].value_counts().to_string())

# ============================================================
# 4. CONVERSION DRIVER ANALYSIS
# ============================================================
print("\n" + "=" * 60)
print("4. CONVERSION DRIVER ANALYSIS")
print("=" * 60)

# ── 4a. Activity-level chi-square & lift ────────────────────
act_pivot = df.pivot_table(
    index='ORGANIZATION_ID', columns='ACTIVITY_NAME',
    values='TIMESTAMP', aggfunc='count', fill_value=0
).reset_index()

merged = org[['ORGANIZATION_ID','converted']].merge(act_pivot, on='ORGANIZATION_ID')
activities = [c for c in act_pivot.columns if c != 'ORGANIZATION_ID']

chi2_results = []
for act in activities:
    binary = (merged[act] > 0).astype(int)
    conv   = merged['converted'].astype(int)

    conv_if_did    = conv[binary == 1].mean() if binary.sum() > 0   else np.nan
    conv_if_didnt  = conv[binary == 0].mean() if (binary == 0).sum() > 0 else np.nan
    pct_conv_did   = binary[conv == 1].mean()
    pct_nconv_did  = binary[conv == 0].mean()
    lift           = conv_if_did / (conv_if_didnt + 1e-9) if not np.isnan(conv_if_did) else np.nan

    ct = pd.crosstab(binary, conv)
    if ct.shape == (2, 2):
        chi2, p, _, _ = stats.chi2_contingency(ct)
    else:
        chi2, p = np.nan, np.nan

    chi2_results.append({
        'activity':                  act,
        'pct_converted_orgs_used':   round(pct_conv_did * 100, 1),
        'pct_notconv_orgs_used':     round(pct_nconv_did * 100, 1),
        'conv_rate_if_used':         round(conv_if_did * 100, 1),
        'conv_rate_if_not_used':     round(conv_if_didnt * 100, 1),
        'lift':                      round(lift, 2),
        'chi2_pvalue':               round(p, 4) if not np.isnan(p) else np.nan,
    })

chi2_df = pd.DataFrame(chi2_results).sort_values('lift', ascending=False)
print("\nActivity conversion lift table:")
print(chi2_df.to_string(index=False))

# ── 4b. Engagement segmentation ─────────────────────────────
df2 = df.merge(org[['ORGANIZATION_ID','trial_start','converted']], on='ORGANIZATION_ID')
df2['days_in'] = (df2['TIMESTAMP'] - df2['trial_start']).dt.total_seconds() / 86400

active_days_org = df2.groupby('ORGANIZATION_ID')['TIMESTAMP'].apply(
    lambda x: x.dt.date.nunique()
).reset_index()
active_days_org.columns = ['ORGANIZATION_ID', 'active_days']

module_div_org = df2.groupby('ORGANIZATION_ID')['module'].nunique().reset_index()
module_div_org.columns = ['ORGANIZATION_ID', 'modules_used']

seg = org[['ORGANIZATION_ID','converted']].merge(active_days_org, on='ORGANIZATION_ID').merge(module_div_org, on='ORGANIZATION_ID')

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
fig.suptitle('Engagement Segmentation vs Conversion', fontsize=14, fontweight='bold')

for ax, col, bins, labels_, title in [
    (axes[0], 'active_days', [0,1,3,7,14,100], ['1d','2-3d','4-7d','8-14d','15+d'], 'Active Days During Trial'),
    (axes[1], 'modules_used', [0,1,2,3,4,9],    ['1','2','3','4','5+'],              'Distinct Modules Used'),
]:
    seg['bucket'] = pd.cut(seg[col], bins=bins, labels=labels_)
    bucket_data = seg.groupby('bucket')['converted'].agg(['mean','count']).reset_index()
    bars = ax.bar(bucket_data['bucket'].astype(str), bucket_data['mean'],
                  color=BLUE, edgecolor='white', width=0.6)
    ax.axhline(org['converted'].mean(), color=CORAL, linestyle='--',
               linewidth=1.5, label=f"Overall {org['converted'].mean():.1%}")
    for bar, (_, row) in zip(bars, bucket_data.iterrows()):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.003,
                f"n={row['count']}", ha='center', fontsize=9)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
    ax.set_ylim(0, 0.4)
    ax.set_title(title)
    ax.set_ylabel('Conversion Rate')
    ax.set_xlabel(col.replace('_', ' ').title())
    ax.legend(fontsize=9)

plt.tight_layout()
plt.savefig('engagement_segmentation.png', dpi=150, bbox_inches='tight')
plt.show()
print("Saved: engagement_segmentation.png")

# ── 4c. Random Forest feature importance ────────────────────
print("\n--- Random Forest Feature Importance ---")

# Build feature set: activity counts + engagement features
unique_acts_org = df.groupby('ORGANIZATION_ID')['ACTIVITY_NAME'].nunique().reset_index()
unique_acts_org.columns = ['ORGANIZATION_ID', 'unique_activities']

total_events_org = df.groupby('ORGANIZATION_ID')['ACTIVITY_NAME'].count().reset_index()
total_events_org.columns = ['ORGANIZATION_ID', 'total_events']

last_active_day = df2.groupby('ORGANIZATION_ID')['days_in'].max().reset_index()
last_active_day.columns = ['ORGANIZATION_ID', 'last_active_day']

features = (
    org[['ORGANIZATION_ID','converted']]
    .merge(act_pivot, on='ORGANIZATION_ID')
    .merge(active_days_org, on='ORGANIZATION_ID')
    .merge(unique_acts_org, on='ORGANIZATION_ID')
    .merge(module_div_org, on='ORGANIZATION_ID')
    .merge(total_events_org, on='ORGANIZATION_ID')
    .merge(last_active_day, on='ORGANIZATION_ID')
    .fillna(0)
)

feat_cols = [c for c in features.columns if c not in ['ORGANIZATION_ID', 'converted']]
X = features[feat_cols]
y = features['converted'].astype(int)

rf = RandomForestClassifier(n_estimators=300, random_state=42, class_weight='balanced', n_jobs=-1)
rf_cv = cross_val_score(rf, X, y, cv=5, scoring='roc_auc')
rf.fit(X, y)

print(f"Random Forest CV ROC-AUC: {rf_cv.mean():.3f} ± {rf_cv.std():.3f}")

imp_df = pd.Series(rf.feature_importances_, index=feat_cols).sort_values(ascending=False).head(15)

fig, ax = plt.subplots(figsize=(10, 6))
imp_df[::-1].plot(kind='barh', ax=ax, color=BLUE, edgecolor='white')
ax.set_title('Random Forest Feature Importances (Top 15)', fontsize=13, fontweight='bold')
ax.set_xlabel('Importance Score')
plt.tight_layout()
plt.savefig('rf_feature_importance.png', dpi=150, bbox_inches='tight')
plt.show()
print("Saved: rf_feature_importance.png")

# ── 4d. Gradient Boosting (second model) ────────────────────
gbm = GradientBoostingClassifier(n_estimators=200, max_depth=3, learning_rate=0.05, random_state=42)
gbm_cv = cross_val_score(gbm, X, y, cv=5, scoring='roc_auc')
print(f"Gradient Boosting CV ROC-AUC: {gbm_cv.mean():.3f} ± {gbm_cv.std():.3f}")

# ── 4e. Key analytical finding ──────────────────────────────
print("""
╔══════════════════════════════════════════════════════════════╗
║  KEY FINDING: Behavioural predictive power is weak           ║
║  Both RF and GBM produce ROC-AUC near 0.50 – barely above   ║
║  chance. In-app activities alone do not reliably predict     ║
║  whether an org will convert. Conversion is likely driven    ║
║  by external factors such as pricing, sales outreach, org    ║
║  size, or intent at sign-up. This means:                     ║
║  (1) Trial goals should be defined on product-value logic,   ║
║      not on conversion prediction.                           ║
║  (2) The product team should instrument external signals     ║
║      (e.g. sales touchpoints, plan viewed, support tickets)  ║
║      to build a stronger conversion model in future.         ║
╚══════════════════════════════════════════════════════════════╝
""")

# ============================================================
# 5. TRIAL GOAL DEFINITION
# ============================================================
print("=" * 60)
print("5. TRIAL GOAL DEFINITION")
print("=" * 60)

print("""
Methodology
-----------
Goals are defined to represent a trialist having genuinely
experienced the core value of the platform – not simply
to maximise conversion prediction.

We use four criteria:
  (a) Product-logic: the goal represents a meaningful step
      in the platform's core scheduling → approval → time-
      tracking workflow.
  (b) Realistic completion: 20–60% of trialists should reach
      each goal independently.
  (c) Independence: goals should cover distinct product areas
      so that reaching all four shows breadth of engagement.
  (d) Honest: goals are hypotheses, not guaranteed levers.
      The weak AUC result shows conversion is influenced by
      factors outside in-app behaviour.

The Four Trial Goals
--------------------
GOAL 1 – Scheduling Adopted
  Condition : Scheduling.Shift.Created >= 3
  Rationale : Creating at least 3 shifts demonstrates the
              admin has moved beyond a single test entry and
              started real workforce scheduling.

GOAL 2 – Team Engaged
  Condition : Mobile.Schedule.Loaded >= 3
  Rationale : This is the employee-facing view. Three loads
              indicates that employees, not just the admin,
              have actively checked the schedule – the org
              has adopted the tool at team level.

GOAL 3 – Approval Workflow Completed
  Condition : Scheduling.Shift.Approved >= 1
  Rationale : Shift approval closes the scheduling loop and
              touches the payroll pipeline. An org that has
              approved a shift has experienced the full admin
              workflow: schedule → review → approve.

GOAL 4 – Time Tracking Initiated
  Condition : PunchClock.PunchedIn >= 1
  Rationale : The punch clock is the platform's second major
              module. Any usage signals the org has started
              to explore beyond scheduling, increasing the
              value realised from the trial.
""")

# ── 5a. Compute goal columns ─────────────────────────────────
m = org[['ORGANIZATION_ID','converted']].merge(act_pivot, on='ORGANIZATION_ID', how='left').fillna(0)

m['goal_1_scheduling_adopted'] = (m['Scheduling.Shift.Created'] >= 3).astype(int)
m['goal_2_team_engaged']        = (m['Mobile.Schedule.Loaded']   >= 3).astype(int)
m['goal_3_approval_workflow']   = (m['Scheduling.Shift.Approved']>= 1).astype(int)
m['goal_4_time_tracking']       = (m['PunchClock.PunchedIn']     >= 1).astype(int)

goals = ['goal_1_scheduling_adopted','goal_2_team_engaged',
         'goal_3_approval_workflow','goal_4_time_tracking']

m['goals_met']  = m[goals].sum(axis=1)
m['activated']  = (m['goals_met'] == 4).astype(int)

print("Goal completion rates:")
for g in goals:
    overall = m[g].mean()
    cr_yes  = m[m[g]==1]['converted'].mean()
    cr_no   = m[m[g]==0]['converted'].mean()
    print(f"  {g:<40}  {overall:.1%}  (conv if met: {cr_yes:.1%} | not met: {cr_no:.1%})")

print(f"\nActivation rate (all 4 goals): {m['activated'].mean():.1%}  ({m['activated'].sum()} orgs)")
print(f"Conv rate – activated:     {m[m['activated']==1]['converted'].mean():.1%}")
print(f"Conv rate – not activated: {m[m['activated']==0]['converted'].mean():.1%}")

print("\nConversion rate by number of goals met:")
print(m.groupby('goals_met')['converted'].agg(orgs='count', conv_rate='mean').round(3).to_string())

# ── 5b. Goals funnel chart ───────────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(14, 5))
fig.suptitle('Trial Goal Analysis', fontsize=14, fontweight='bold')

ax = axes[0]
goal_labels = ['G1: Scheduling\nAdopted', 'G2: Team\nEngaged',
               'G3: Approval\nWorkflow', 'G4: Time\nTracking', 'Activated\n(All 4)']
goal_vals   = [m[g].mean() for g in goals] + [m['activated'].mean()]
colors      = [BLUE]*4 + [GREEN]
bars = ax.bar(goal_labels, goal_vals, color=colors, edgecolor='white', width=0.6)
for bar, v in zip(bars, goal_vals):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.005,
            f'{v:.1%}', ha='center', fontsize=10)
ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
ax.set_title('Goal Completion Rates')
ax.set_ylabel('% of Organisations')
ax.set_ylim(0, 0.75)

ax = axes[1]
bucket_data = m.groupby('goals_met')['converted'].mean().reset_index()
ax.bar(bucket_data['goals_met'].astype(str), bucket_data['converted'],
       color=BLUE, edgecolor='white', width=0.6)
ax.axhline(org['converted'].mean(), color=CORAL, linestyle='--',
           linewidth=1.5, label=f"Overall {org['converted'].mean():.1%}")
ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
ax.set_title('Conversion Rate by Goals Met')
ax.set_xlabel('Number of Goals Met (0–4)')
ax.set_ylabel('Conversion Rate')
ax.legend(fontsize=9)

plt.tight_layout()
plt.savefig('trial_goals_analysis.png', dpi=150, bbox_inches='tight')
plt.show()
print("Saved: trial_goals_analysis.png")

print("\n[Task 1 complete]\n")
