import pandas as pd
import numpy as np
from pathlib import Path

INPUT = "phase2/phase2_features.csv"
OUTPUT = Path("phase2/automation_propensity.csv")

df = pd.read_csv(INPUT)

# ==================================================
# NUMERIC CLEANUP
# ==================================================

for col in [
    "Hashtag_Repetition_Index",
    "Posting_Frequency_Est_Posts_Per_Month",
    "Hashtag_Count"
]:
    df[col] = pd.to_numeric(
        df[col],
        errors="coerce"
    ).fillna(0)

# ==================================================
# PERCENTILE FEATURES
# Higher values = stronger observable pattern
# ==================================================

df["Repetition_Percentile"] = (
    df["Hashtag_Repetition_Index"]
    .rank(
        pct=True,
        method="average"
    )
)

df["Posting_Frequency_Percentile"] = (
    df["Posting_Frequency_Est_Posts_Per_Month"]
    .rank(
        pct=True,
        method="average"
    )
)

df["Hashtag_Count_Percentile"] = (
    df["Hashtag_Count"]
    .rank(
        pct=True,
        method="average"
    )
)

# ==================================================
# TRANSPARENT PROPENSITY SCORE
#
# This is NOT proof of automation usage.
# It measures observable public posting/hashtag patterns.
# ==================================================

df["Automation_Propensity_Score"] = (
    100 * (
        0.45 * df["Repetition_Percentile"]
        + 0.35 * df["Posting_Frequency_Percentile"]
        + 0.20 * df["Hashtag_Count_Percentile"]
    )
).round(2)

# ==================================================
# LIKELIHOOD BANDS
# ==================================================

df["Automation_Propensity_Band"] = pd.cut(
    df["Automation_Propensity_Score"],
    bins=[
        -np.inf,
        40,
        60,
        75,
        np.inf
    ],
    labels=[
        "Low",
        "Moderate",
        "Elevated",
        "High Pattern Propensity"
    ]
)

# Existing manual-review flag is used ONLY for comparison,
# not as an input to the score.
df["Existing_Pattern_Review"] = (
    df["Automation_Review"]
    .fillna("")
)

# ==================================================
# OUTPUT
# ==================================================

out = df[
    [
        "Instagram_Handle",
        "Category_Niche",
        "Followers",
        "Posting_Frequency_Est_Posts_Per_Month",
        "Hashtag_Count",
        "Hashtag_Repetition_Index",
        "Automation_Propensity_Score",
        "Automation_Propensity_Band",
        "Existing_Pattern_Review"
    ]
].copy()

out = out.sort_values(
    "Automation_Propensity_Score",
    ascending=False
).reset_index(drop=True)

out.to_csv(
    OUTPUT,
    index=False
)

print("====================================")
print("AUTOMATION PROPENSITY COMPLETE")
print("====================================")

print("ROWS:", len(out))
print(
    "UNIQUE HANDLES:",
    out["Instagram_Handle"].nunique()
)

print("\nPROPENSITY BANDS:")
print(
    out[
        "Automation_Propensity_Band"
    ].value_counts()
)

print("\nTOP 20:")
print(
    out.head(20).to_string(
        index=False
    )
)

print("\nEXISTING MANUAL REVIEW FLAGS:")
print(
    out[
        "Existing_Pattern_Review"
    ].value_counts()
)

print("\nSAVED:", OUTPUT)
