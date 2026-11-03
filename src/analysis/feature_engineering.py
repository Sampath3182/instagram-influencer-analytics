import pandas as pd
import numpy as np
import re
from pathlib import Path

INPUT = "phase1_master_2024.csv"
OUTPUT = Path("phase2/phase2_features.csv")

df = pd.read_csv(INPUT)

def clean_text(x):
    if pd.isna(x):
        return ""
    x = str(x).strip()
    if x.lower() in {"nan", "none", "not available"}:
        return ""
    return x

def hashtag_count(x):
    text = clean_text(x)
    if not text:
        return 0

    hashtags = re.findall(r"#\w+", text)
    if hashtags:
        return len(set(h.lower() for h in hashtags))

    parts = [
        p.strip()
        for p in re.split(r"[,;|]+", text)
        if p.strip()
    ]
    return len(set(p.lower() for p in parts))

def theme_count(x):
    text = clean_text(x)
    if not text:
        return 0
    return len([
        p for p in text.split(",")
        if p.strip()
    ])

# Numeric cleanup
numeric_cols = [
    "Followers",
    "Following",
    "Total_Posts",
    "Engagement_Rate_Percent",
    "Posting_Frequency_Est_Posts_Per_Month",
    "Hashtag_Repetition_Index",
]

for col in numeric_cols:
    df[col] = pd.to_numeric(
        df[col],
        errors="coerce"
    )

# Log transformed variables
df["Followers_Log"] = np.log1p(
    df["Followers"].clip(lower=0)
)

df["Following_Log"] = np.log1p(
    df["Following"].fillna(0).clip(lower=0)
)

df["Total_Posts_Log"] = np.log1p(
    df["Total_Posts"].fillna(0).clip(lower=0)
)

# Target transformation for skewed engagement
df["Engagement_Log"] = np.log1p(
    df["Engagement_Rate_Percent"].clip(lower=0)
)

# Engagement bands for analysis only
df["Engagement_Band"] = pd.cut(
    df["Engagement_Rate_Percent"],
    bins=[-np.inf, 2, 5, 10, 25, np.inf],
    labels=[
        "Very Low",
        "Low",
        "Moderate",
        "High",
        "Very High"
    ]
)

# Posting activity
df["Posting_Frequency_Log"] = np.log1p(
    df["Posting_Frequency_Est_Posts_Per_Month"]
    .fillna(0)
    .clip(lower=0)
)

# Public contact availability
df["Has_Public_Email"] = (
    df["Public_Contact_Email"]
    .fillna("")
    .astype(str)
    .str.strip()
    .str.lower()
    .ne("not available")
).astype(int)

# Hashtag features
df["Hashtag_Count"] = (
    df["Cleaned_Hashtags"]
    .apply(hashtag_count)
)

df["Hashtag_Repetition_Index"] = (
    df["Hashtag_Repetition_Index"]
    .fillna(0)
)

# Theme features
df["Theme_Count"] = (
    df["Content_Themes"]
    .apply(theme_count)
)

# Bio NLP features
df["Bio_Clean"] = (
    df["Bio"]
    .apply(clean_text)
)

df["Bio_Length"] = (
    df["Bio_Clean"]
    .str.len()
)

df["Bio_Word_Count"] = (
    df["Bio_Clean"]
    .apply(
        lambda x: len(
            re.findall(r"\b\w+\b", x)
        )
    )
)

# Combined text for NLP / classification
df["NLP_Text"] = (
    df["Bio_Clean"].fillna("")
    + " "
    + df["Cleaned_Hashtags"]
        .apply(clean_text)
    + " "
    + df["Content_Themes"]
        .apply(clean_text)
).str.strip()

# Automation pattern proxy
df["Automation_Pattern_Flag"] = (
    df["Automation_Review"]
    .fillna("")
    .eq("Pattern worth manual review")
).astype(int)

# Useful follower/following relationship
df["Follower_Following_Ratio"] = (
    df["Followers"]
    / df["Following"].replace(0, np.nan)
)

df["Follower_Following_Ratio"] = (
    df["Follower_Following_Ratio"]
    .replace([np.inf, -np.inf], np.nan)
    .fillna(0)
)

OUTPUT.parent.mkdir(
    parents=True,
    exist_ok=True
)

df.to_csv(
    OUTPUT,
    index=False
)

print("====================================")
print("PHASE 2 FEATURE ENGINEERING COMPLETE")
print("====================================")
print("ROWS:", len(df))
print("UNIQUE HANDLES:", df["Instagram_Handle"].nunique())
print("MISSING ENGAGEMENT:", df["Engagement_Rate_Percent"].isna().sum())
print("MISSING NLP TEXT:", (df["NLP_Text"].str.len() == 0).sum())
print("PUBLIC EMAIL FLAG:", df["Has_Public_Email"].sum())
print("AUTOMATION PATTERN FLAG:", df["Automation_Pattern_Flag"].sum())

print("\nENGAGEMENT BANDS:")
print(df["Engagement_Band"].value_counts().sort_index())

print("\nNEW FEATURE COLUMNS:")
for c in [
    "Followers_Log",
    "Following_Log",
    "Total_Posts_Log",
    "Engagement_Log",
    "Engagement_Band",
    "Posting_Frequency_Log",
    "Has_Public_Email",
    "Hashtag_Count",
    "Theme_Count",
    "Bio_Length",
    "Bio_Word_Count",
    "NLP_Text",
    "Automation_Pattern_Flag",
    "Follower_Following_Ratio",
]:
    print("-", c)

print("\nSAVED:", OUTPUT)
