import argparse
import os
import re
from datetime import date

import pandas as pd


# ==================================================
# COMMAND LINE
#
# Example:
#
# python .\build_batch_master.py batch_02
# ==================================================

parser = argparse.ArgumentParser()

parser.add_argument(
    "batch_id"
)

args = parser.parse_args()


BATCH_ID = (
    args.batch_id
    .strip()
    .lower()
)


if not re.fullmatch(
    r"batch_\d+",
    BATCH_ID
):
    raise ValueError(
        "batch_id must look like batch_02"
    )


# ==================================================
# PATHS
# ==================================================

QUEUE_FILE = "candidate_accounts.csv"

BATCH_FOLDER = os.path.join(
    "batches",
    BATCH_ID
)


PROFILE_FILE = os.path.join(
    BATCH_FOLDER,
    "profiles.csv"
)

ENGAGEMENT_FILE = os.path.join(
    BATCH_FOLDER,
    "engagement.csv"
)

FREQUENCY_FILE = os.path.join(
    BATCH_FOLDER,
    "posting_frequency.csv"
)

CONTACT_FILE = os.path.join(
    BATCH_FOLDER,
    "contact_emails.csv"
)

HASHTAG_FILE = os.path.join(
    BATCH_FOLDER,
    "hashtags.csv"
)

CLEAN_HASHTAG_FILE = os.path.join(
    BATCH_FOLDER,
    "cleaned_hashtags.csv"
)

THEME_FILE = os.path.join(
    BATCH_FOLDER,
    "content_themes.csv"
)

AUTOMATION_FILE = os.path.join(
    BATCH_FOLDER,
    "automation_usage.csv"
)


OUTPUT_CSV = os.path.join(
    BATCH_FOLDER,
    "master.csv"
)

OUTPUT_XLSX = os.path.join(
    BATCH_FOLDER,
    "master.xlsx"
)


# ==================================================
# CHECK REQUIRED FILES
# ==================================================

required_files = [
    QUEUE_FILE,
    PROFILE_FILE,
    ENGAGEMENT_FILE,
    FREQUENCY_FILE,
    CONTACT_FILE,
    HASHTAG_FILE,
    CLEAN_HASHTAG_FILE,
    THEME_FILE,
    AUTOMATION_FILE
]


for file_path in required_files:

    if not os.path.exists(
        file_path
    ):

        raise FileNotFoundError(
            f"Missing required file: {file_path}"
        )


# ==================================================
# HELPER
# ==================================================

def normalize_username_column(
    dataframe,
    column
):

    dataframe[column] = (
        dataframe[column]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    return dataframe


# ==================================================
# LOAD QUEUE
# ==================================================

queue = pd.read_csv(
    QUEUE_FILE
)


queue = normalize_username_column(
    queue,
    "username"
)


# Only accounts that survived engagement quality checks
successful = queue[
    (
        queue["batch_id"]
        == BATCH_ID
    )
    &
    (
        queue["dataset_status"]
        == "Engagement Complete"
    )
][
    [
        "username",
        "notes"
    ]
].copy()


print("\n====================================")
print("BUILD BATCH MASTER")
print("====================================")

print(
    "Batch:",
    BATCH_ID
)

print(
    "Successful queue accounts:",
    len(successful)
)


# ==================================================
# LOAD PROFILE DATA
# ==================================================

profiles = pd.read_csv(
    PROFILE_FILE
)


profiles = normalize_username_column(
    profiles,
    "Instagram Handle"
)


profiles = profiles[
    [
        "Name / Username",
        "Instagram Handle",
        "Number of Followers",
        "Following",
        "Total Posts",
        "Category / Niche",
        "Bio",
        "Profile_URL",
        "Eligibility",
        "Status"
    ]
].copy()


profiles = profiles.rename(
    columns={
        "Name / Username":
            "Name_Username",

        "Instagram Handle":
            "username",

        "Number of Followers":
            "Followers",

        "Total Posts":
            "Total_Posts",

        "Category / Niche":
            "Category_Niche",

        "Status":
            "Profile_Status"
    }
)


# ==================================================
# LOAD ENGAGEMENT
# ==================================================

engagement = pd.read_csv(
    ENGAGEMENT_FILE
)


engagement = normalize_username_column(
    engagement,
    "username"
)


engagement = engagement[
    [
        "username",
        "avg_likes_10",
        "avg_comments_10",
        "engagement_rate",
        "latest_posts_used",
        "status"
    ]
].copy()


engagement = engagement.rename(
    columns={
        "avg_likes_10":
            "Avg_Likes_10",

        "avg_comments_10":
            "Avg_Comments_10",

        "engagement_rate":
            "Engagement_Rate_Percent",

        "latest_posts_used":
            "Engagement_Posts_Used",

        "status":
            "Engagement_Status"
    }
)


# ==================================================
# LOAD POSTING FREQUENCY
# ==================================================

frequency = pd.read_csv(
    FREQUENCY_FILE
)


frequency = normalize_username_column(
    frequency,
    "username"
)


frequency = frequency[
    [
        "username",
        "posting_frequency_est_posts_per_month",
        "status"
    ]
].copy()


frequency = frequency.rename(
    columns={
        "posting_frequency_est_posts_per_month":
            "Posting_Frequency_Est_Posts_Per_Month",

        "status":
            "Posting_Frequency_Status"
    }
)


# ==================================================
# LOAD PUBLIC EMAIL
# ==================================================

contacts = pd.read_csv(
    CONTACT_FILE
)


contacts = normalize_username_column(
    contacts,
    "username"
)


contacts = contacts[
    [
        "username",
        "public_contact_email"
    ]
].copy()


contacts = contacts.rename(
    columns={
        "public_contact_email":
            "Public_Contact_Email"
    }
)


# ==================================================
# LOAD RAW HASHTAGS
# ==================================================

hashtags = pd.read_csv(
    HASHTAG_FILE
)


hashtags = normalize_username_column(
    hashtags,
    "username"
)


hashtags = hashtags[
    [
        "username",
        "top_hashtags"
    ]
].copy()


hashtags = hashtags.rename(
    columns={
        "top_hashtags":
            "Top_Hashtags"
    }
)


# ==================================================
# LOAD CLEANED HASHTAGS
# ==================================================

cleaned = pd.read_csv(
    CLEAN_HASHTAG_FILE
)


cleaned = normalize_username_column(
    cleaned,
    "username"
)


cleaned = cleaned[
    [
        "username",
        "top_cleaned_hashtags",
        "hashtag_repetition_index"
    ]
].copy()


cleaned = cleaned.rename(
    columns={
        "top_cleaned_hashtags":
            "Cleaned_Hashtags",

        "hashtag_repetition_index":
            "Hashtag_Repetition_Index"
    }
)


# ==================================================
# LOAD THEMES
# ==================================================

themes = pd.read_csv(
    THEME_FILE
)


themes = normalize_username_column(
    themes,
    "username"
)


themes = themes[
    [
        "username",
        "content_themes",
        "theme_scores",
        "theme_source"
    ]
].copy()


themes = themes.rename(
    columns={
        "content_themes":
            "Content_Themes",

        "theme_scores":
            "Theme_Scores",

        "theme_source":
            "Theme_Source"
    }
)


# ==================================================
# LOAD AUTOMATION REVIEW
# ==================================================

automation = pd.read_csv(
    AUTOMATION_FILE
)


automation = normalize_username_column(
    automation,
    "username"
)


automation = automation[
    [
        "username",
        "automation_usage",
        "automation_signals",
        "automation_review"
    ]
].copy()


automation = automation.rename(
    columns={
        "automation_usage":
            "Automation_Usage",

        "automation_signals":
            "Automation_Signals",

        "automation_review":
            "Automation_Review"
    }
)


# ==================================================
# MERGE EVERYTHING
# ==================================================

master = successful.copy()


master = master.merge(
    profiles,
    on="username",
    how="left"
)


master = master.merge(
    engagement,
    on="username",
    how="left"
)


master = master.merge(
    frequency,
    on="username",
    how="left"
)


master = master.merge(
    contacts,
    on="username",
    how="left"
)


master = master.merge(
    hashtags,
    on="username",
    how="left"
)


master = master.merge(
    cleaned,
    on="username",
    how="left"
)


master = master.merge(
    themes,
    on="username",
    how="left"
)


master = master.merge(
    automation,
    on="username",
    how="left"
)


# ==================================================
# FINAL FIELDS
# ==================================================

master[
    "Instagram_Handle"
] = master[
    "username"
]


master[
    "Notes"
] = master[
    "notes"
]


# We did not separately store a profile-collection
# timestamp in the early collector version.
# Therefore this records the batch master build date.
master[
    "Collected_Date"
] = date.today().isoformat()


# ==================================================
# FINAL COLUMN ORDER
#
# Matches our existing Phase 1 master schema.
# ==================================================

FINAL_COLUMNS = [

    "Name_Username",
    "Instagram_Handle",
    "Followers",
    "Following",
    "Total_Posts",
    "Category_Niche",

    "Avg_Likes_10",
    "Avg_Comments_10",
    "Engagement_Rate_Percent",
    "Engagement_Posts_Used",

    "Posting_Frequency_Est_Posts_Per_Month",

    "Public_Contact_Email",

    "Top_Hashtags",
    "Cleaned_Hashtags",

    "Content_Themes",
    "Theme_Scores",
    "Theme_Source",

    "Automation_Usage",
    "Automation_Signals",
    "Automation_Review",

    "Hashtag_Repetition_Index",

    "Bio",
    "Profile_URL",

    "Eligibility",
    "Profile_Status",
    "Engagement_Status",
    "Posting_Frequency_Status",

    "Notes",
    "Collected_Date"
]


master = master[
    FINAL_COLUMNS
].copy()


# ==================================================
# SAVE
# ==================================================

master.to_csv(
    OUTPUT_CSV,
    index=False
)


master.to_excel(
    OUTPUT_XLSX,
    index=False
)


# ==================================================
# VALIDATION
# ==================================================

print("\n====================================")
print("VALIDATION")
print("====================================")


print(
    "Rows:",
    len(master)
)


print(
    "Unique handles:",
    master[
        "Instagram_Handle"
    ].nunique()
)


print(
    "Duplicate handles:",
    master[
        "Instagram_Handle"
    ].duplicated().sum()
)


print(
    "Followers >= 1M:",
    (
        master[
            "Followers"
        ]
        >= 1_000_000
    ).sum()
)


print(
    "Missing engagement:",
    master[
        "Engagement_Rate_Percent"
    ].isna().sum()
)


print(
    "Missing posting frequency:",
    master[
        "Posting_Frequency_Est_Posts_Per_Month"
    ].isna().sum()
)


print(
    "Missing themes:",
    master[
        "Content_Themes"
    ].isna().sum()
)


print(
    "Missing automation:",
    master[
        "Automation_Usage"
    ].isna().sum()
)


print(
    "Missing emails:",
    master[
        "Public_Contact_Email"
    ].isna().sum()
)


print(
    "\nFiles saved:"
)

print(
    OUTPUT_CSV
)

print(
    OUTPUT_XLSX
)


print("\n====================================")
print("BATCH MASTER COMPLETE")
print("====================================")