import argparse
import os
import re
import pandas as pd


# ==================================================
# COMMAND LINE
#
# Example:
#
# python .\calculate_posting_frequency.py batch_02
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
# FILES
# ==================================================

QUEUE_FILE = "candidate_accounts.csv"

BATCH_FOLDER = os.path.join(
    "batches",
    BATCH_ID
)

AUDIT_FILE = os.path.join(
    BATCH_FOLDER,
    "engagement_posts.csv"
)

OUTPUT_FILE = os.path.join(
    BATCH_FOLDER,
    "posting_frequency.csv"
)


# ==================================================
# LOAD DATA
# ==================================================

queue = pd.read_csv(
    QUEUE_FILE
)

audit = pd.read_csv(
    AUDIT_FILE
)


queue["username"] = (
    queue["username"]
    .astype(str)
    .str.strip()
    .str.lower()
)


audit["username"] = (
    audit["username"]
    .astype(str)
    .str.strip()
    .str.lower()
)


# ==================================================
# SUCCESSFUL ACCOUNTS ONLY
# ==================================================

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
].copy()


print("\n====================================")
print("POSTING FREQUENCY")
print("====================================")

print(
    "Batch:",
    BATCH_ID
)

print(
    "Successful engagement accounts:",
    len(successful)
)


# ==================================================
# ENSURE QUEUE STATUS COLUMN EXISTS
# ==================================================

if "posting_frequency_status" not in queue.columns:

    queue[
        "posting_frequency_status"
    ] = "Not Started"


# ==================================================
# CALCULATE
# ==================================================

results = []


for _, row in successful.iterrows():

    username = row[
        "username"
    ]


    account_posts = audit[
        audit["username"]
        == username
    ].copy()


    # Remove duplicate post URLs just in case
    account_posts = (
        account_posts
        .drop_duplicates(
            subset=[
                "post_url"
            ]
        )
        .copy()
    )


    # Parse saved Instagram timestamps
    account_posts[
        "post_date"
    ] = pd.to_datetime(
        account_posts[
            "post_date"
        ],
        errors="coerce",
        format="mixed"
    )


    # Keep posts with valid dates
    dated_posts = (
        account_posts
        .dropna(
            subset=[
                "post_date"
            ]
        )
        .sort_values(
            by="post_date",
            ascending=False
        )
    )


    # Use latest 10 posts
    latest_10 = dated_posts.head(
        10
    ).copy()


    posts_used = len(
        latest_10
    )


    frequency = None
    span_days = None
    newest_date = None
    oldest_date = None


    if posts_used < 10:

        status = (
            "Insufficient Dated Posts"
        )


    else:

        newest_date = latest_10[
            "post_date"
        ].max()


        oldest_date = latest_10[
            "post_date"
        ].min()


        elapsed_seconds = (
            newest_date
            - oldest_date
        ).total_seconds()


        span_days = (
            elapsed_seconds
            / 86400
        )


        if span_days <= 0:

            status = (
                "Unable - Zero Time Span"
            )


        else:

            # 10 posts contain 9 intervals.
            #
            # Convert recent posting pace
            # to an estimated 30-day rate.
            frequency = (
                9
                / span_days
            ) * 30


            frequency = round(
                frequency,
                2
            )


            span_days = round(
                span_days,
                4
            )


            status = "Calculated"


    results.append({

        "username":
            username,

        "posts_used":
            posts_used,

        "newest_post_date":
            newest_date,

        "oldest_post_date":
            oldest_date,

        "span_days":
            span_days,

        "posting_frequency_est_posts_per_month":
            frequency,

        "status":
            status,

        "method":
            "9 intervals across latest 10 dated posts, scaled to 30 days"
    })


    # ==================================================
    # UPDATE QUEUE STATUS
    # ==================================================

    mask = (
        (
            queue["batch_id"]
            == BATCH_ID
        )
        &
        (
            queue["username"]
            == username
        )
    )


    queue.loc[
        mask,
        "posting_frequency_status"
    ] = status


# ==================================================
# SAVE
# ==================================================

results_df = pd.DataFrame(
    results
)


results_df.to_csv(
    OUTPUT_FILE,
    index=False
)


queue.to_csv(
    QUEUE_FILE,
    index=False
)


# ==================================================
# VALIDATION
# ==================================================

print("\nResults:")

print(
    results_df[
        [
            "username",
            "posts_used",
            "span_days",
            "posting_frequency_est_posts_per_month",
            "status"
        ]
    ].to_string(
        index=False
    )
)


print("\nStatus counts:")

print(
    results_df[
        "status"
    ].value_counts()
)


print("\nValidation:")

print(
    "Rows:",
    len(results_df)
)

print(
    "Unique usernames:",
    results_df[
        "username"
    ].nunique()
)

print(
    "Missing frequency:",
    results_df[
        "posting_frequency_est_posts_per_month"
    ].isna().sum()
)


print(
    "\nSaved:",
    OUTPUT_FILE
)