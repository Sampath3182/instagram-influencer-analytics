import argparse
import os
import re

import pandas as pd


# ==================================================
# COMMAND LINE
#
# Example:
#
# python .\derive_automation_signals.py batch_02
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

FREQUENCY_FILE = os.path.join(
    BATCH_FOLDER,
    "posting_frequency.csv"
)

HASHTAG_FILE = os.path.join(
    BATCH_FOLDER,
    "cleaned_hashtags.csv"
)

OUTPUT_FILE = os.path.join(
    BATCH_FOLDER,
    "automation_usage.csv"
)


# ==================================================
# LOAD
# ==================================================

queue = pd.read_csv(
    QUEUE_FILE
)

frequency = pd.read_csv(
    FREQUENCY_FILE
)

hashtags = pd.read_csv(
    HASHTAG_FILE
)


queue["username"] = (
    queue["username"]
    .astype(str)
    .str.strip()
    .str.lower()
)

frequency["username"] = (
    frequency["username"]
    .astype(str)
    .str.strip()
    .str.lower()
)

hashtags["username"] = (
    hashtags["username"]
    .astype(str)
    .str.strip()
    .str.lower()
)


# ==================================================
# SUCCESSFUL ACCOUNTS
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
print("AUTOMATION SIGNAL REVIEW")
print("====================================")

print(
    "Batch:",
    BATCH_ID
)

print(
    "Successful accounts:",
    len(successful)
)


# ==================================================
# DERIVE OBSERVABLE SIGNALS
# ==================================================

results = []


for _, row in successful.iterrows():

    username = row[
        "username"
    ]


    # --------------------------------------------------
    # POSTING FREQUENCY
    # --------------------------------------------------

    freq_row = frequency[
        frequency["username"]
        == username
    ]


    if freq_row.empty:

        posting_frequency = None

    else:

        posting_frequency = freq_row[
            "posting_frequency_est_posts_per_month"
        ].iloc[0]


    # --------------------------------------------------
    # HASHTAG REPETITION
    # --------------------------------------------------

    hashtag_row = hashtags[
        hashtags["username"]
        == username
    ]


    if hashtag_row.empty:

        repetition_index = None

    else:

        repetition_index = hashtag_row[
            "hashtag_repetition_index"
        ].iloc[0]


    # --------------------------------------------------
    # OBSERVABLE SIGNALS
    #
    # These are only patterns.
    # They do NOT prove automation.
    # --------------------------------------------------

    signals = []


    if (
        posting_frequency is not None
        and
        pd.notna(posting_frequency)
        and
        posting_frequency >= 60
    ):

        signals.append(
            "Very high recent posting rate"
        )


    if (
        repetition_index is not None
        and
        pd.notna(repetition_index)
        and
        repetition_index >= 0.80
    ):

        signals.append(
            "Very high hashtag repetition"
        )


    # --------------------------------------------------
    # REVIEW RESULT
    # --------------------------------------------------

    if signals:

        review = (
            "Pattern worth manual review"
        )

        signal_text = "; ".join(
            signals
        )

    else:

        review = (
            "No strong public signal"
        )

        signal_text = (
            "No strong observable pattern"
        )


    # IMPORTANT:
    # Public Instagram activity alone does not prove
    # use of scheduling/bot/automation software.
    automation_usage = (
        "Not Publicly Verifiable"
    )


    results.append({

        "username":
            username,

        "automation_usage":
            automation_usage,

        "posting_frequency_est_posts_per_month":
            posting_frequency,

        "hashtag_repetition_index":
            repetition_index,

        "automation_signals":
            signal_text,

        "automation_review":
            review,

        "method_note":
            (
                "Public posting and hashtag patterns only; "
                "does not prove automation software usage."
            )
    })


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


# ==================================================
# RESULTS
# ==================================================

print("\nResults:")


print(
    results_df[
        [
            "username",
            "posting_frequency_est_posts_per_month",
            "hashtag_repetition_index",
            "automation_usage",
            "automation_review"
        ]
    ].to_string(
        index=False
    )
)


print("\nReview counts:")


print(
    results_df[
        "automation_review"
    ].value_counts()
)


# ==================================================
# VALIDATION
# ==================================================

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
    "Missing automation usage:",
    results_df[
        "automation_usage"
    ].isna().sum()
)


print(
    "\nSaved:",
    OUTPUT_FILE
)