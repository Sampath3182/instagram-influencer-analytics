import pandas as pd
import numpy as np
from pathlib import Path

FEATURES = "phase2/phase2_features.csv"
PREDICTIONS = "phase2/engagement_predictions_oof.csv"
AUTOMATION = "phase2/automation_propensity.csv"

OUTDIR = Path("phase2")
OUTDIR.mkdir(exist_ok=True)

df = pd.read_csv(FEATURES)

pred = pd.read_csv(PREDICTIONS)[
    [
        "Instagram_Handle",
        "Predicted_Engagement_Percent"
    ]
]

auto = pd.read_csv(AUTOMATION)[
    [
        "Instagram_Handle",
        "Automation_Propensity_Score",
        "Automation_Propensity_Band"
    ]
]

# ==================================================
# MERGE
# ==================================================

df = df.merge(
    pred,
    on="Instagram_Handle",
    how="left"
)

df = df.merge(
    auto,
    on="Instagram_Handle",
    how="left"
)

# ==================================================
# NUMERIC CLEANUP
# ==================================================

numeric_cols = [
    "Followers",
    "Engagement_Rate_Percent",
    "Predicted_Engagement_Percent",
    "Posting_Frequency_Est_Posts_Per_Month",
    "Hashtag_Count"
]

for col in numeric_cols:
    df[col] = pd.to_numeric(
        df[col],
        errors="coerce"
    ).fillna(0)

# ==================================================
# ROBUST PERCENTILE COMPONENTS
#
# Ranking by percentiles prevents extreme values
# such as very high engagement or posting frequency
# from dominating the final score.
# ==================================================

df["Observed_Engagement_Score"] = (
    df["Engagement_Rate_Percent"]
    .rank(
        pct=True,
        method="average"
    ) * 100
)

df["Predicted_Engagement_Score"] = (
    df["Predicted_Engagement_Percent"]
    .rank(
        pct=True,
        method="average"
    ) * 100
)

df["Reach_Score"] = (
    df["Followers"]
    .rank(
        pct=True,
        method="average"
    ) * 100
)

df["Posting_Consistency_Score"] = (
    df["Posting_Frequency_Est_Posts_Per_Month"]
    .rank(
        pct=True,
        method="average"
    ) * 100
)

df["Hashtag_Diversity_Score"] = (
    df["Hashtag_Count"]
    .rank(
        pct=True,
        method="average"
    ) * 100
)

# ==================================================
# FINAL INFLUENCER SCORE
#
# Observed engagement gets the highest weight.
# Predicted engagement gets lower weight because
# the holdout model showed weak predictive power.
# ==================================================

df["Influencer_Score"] = (
    0.50 * df["Observed_Engagement_Score"]
    + 0.10 * df["Predicted_Engagement_Score"]
    + 0.20 * df["Reach_Score"]
    + 0.10 * df["Posting_Consistency_Score"]
    + 0.10 * df["Hashtag_Diversity_Score"]
).round(2)

# ==================================================
# GLOBAL RANK
# ==================================================

df = df.sort_values(
    [
        "Influencer_Score",
        "Engagement_Rate_Percent",
        "Followers"
    ],
    ascending=[
        False,
        False,
        False
    ]
).reset_index(drop=True)

df["Overall_Rank"] = (
    np.arange(1, len(df) + 1)
)

# ==================================================
# CATEGORY RANK
# ==================================================

df["Category_Rank"] = (
    df.groupby(
        "Category_Niche"
    )["Influencer_Score"]
    .rank(
        method="first",
        ascending=False
    )
    .astype(int)
)

# ==================================================
# OUTPUT COLUMNS
# ==================================================

ranked = df[
    [
        "Overall_Rank",
        "Category_Rank",
        "Instagram_Handle",
        "Name_Username",
        "Category_Niche",
        "Followers",
        "Engagement_Rate_Percent",
        "Predicted_Engagement_Percent",
        "Posting_Frequency_Est_Posts_Per_Month",
        "Hashtag_Count",
        "Content_Themes",
        "Public_Contact_Email",
        "Automation_Propensity_Score",
        "Automation_Propensity_Band",
        "Observed_Engagement_Score",
        "Predicted_Engagement_Score",
        "Reach_Score",
        "Posting_Consistency_Score",
        "Hashtag_Diversity_Score",
        "Influencer_Score",
        "Profile_URL"
    ]
].copy()

ranked.to_csv(
    OUTDIR / "ranked_influencers.csv",
    index=False
)

# ==================================================
# TOP INFLUENCERS BY CATEGORY
# ==================================================

top_by_category = (
    ranked[
        ranked["Category_Rank"] <= 10
    ]
    .sort_values(
        [
            "Category_Niche",
            "Category_Rank"
        ]
    )
)

top_by_category.to_csv(
    OUTDIR / "top_influencers_by_category.csv",
    index=False
)

# ==================================================
# VALIDATION
# ==================================================

print("====================================")
print("INFLUENCER RANKING COMPLETE")
print("====================================")

print("ROWS:", len(ranked))
print(
    "UNIQUE HANDLES:",
    ranked["Instagram_Handle"].nunique()
)
print(
    "DUPLICATES:",
    ranked[
        "Instagram_Handle"
    ].duplicated().sum()
)

print(
    "MISSING SCORE:",
    ranked[
        "Influencer_Score"
    ].isna().sum()
)

print(
    "RANK MIN:",
    ranked["Overall_Rank"].min()
)
print(
    "RANK MAX:",
    ranked["Overall_Rank"].max()
)

print("\nTOP 20 OVERALL:")
print(
    ranked[
        [
            "Overall_Rank",
            "Instagram_Handle",
            "Category_Niche",
            "Followers",
            "Engagement_Rate_Percent",
            "Predicted_Engagement_Percent",
            "Influencer_Score"
        ]
    ]
    .head(20)
    .to_string(index=False)
)

print("\nTOP CATEGORY COUNTS:")
print(
    top_by_category[
        "Category_Niche"
    ].value_counts()
    .head(20)
)

print("\nSAVED:")
print(
    OUTDIR /
    "ranked_influencers.csv"
)
print(
    OUTDIR /
    "top_influencers_by_category.csv"
)

