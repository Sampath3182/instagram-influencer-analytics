import argparse
import os
import re

import pandas as pd


# ==================================================
# COMMAND LINE
#
# Example:
#
# python .\merge_batch_into_master.py batch_02 phase1_master_40.csv
# ==================================================

parser = argparse.ArgumentParser()

parser.add_argument(
    "batch_id"
)

parser.add_argument(
    "base_master"
)

args = parser.parse_args()


BATCH_ID = (
    args.batch_id
    .strip()
    .lower()
)

BASE_MASTER = args.base_master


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

BATCH_MASTER = os.path.join(
    "batches",
    BATCH_ID,
    "master.csv"
)


if not os.path.exists(
    BASE_MASTER
):
    raise FileNotFoundError(
        f"Base master not found: {BASE_MASTER}"
    )


if not os.path.exists(
    BATCH_MASTER
):
    raise FileNotFoundError(
        f"Batch master not found: {BATCH_MASTER}"
    )


# ==================================================
# LOAD
# ==================================================

base = pd.read_csv(
    BASE_MASTER
)

batch = pd.read_csv(
    BATCH_MASTER
)


print("\n====================================")
print("MERGE BATCH INTO MASTER")
print("====================================")

print(
    "Batch:",
    BATCH_ID
)

print(
    "Base master:",
    BASE_MASTER
)

print(
    "Base rows:",
    len(base)
)

print(
    "Batch rows:",
    len(batch)
)


# ==================================================
# SCHEMA CHECK
# ==================================================

base_columns = list(
    base.columns
)

batch_columns = list(
    batch.columns
)


if base_columns != batch_columns:

    print("\nSCHEMA MISMATCH")


    only_base = [
        column
        for column in base_columns
        if column not in batch_columns
    ]


    only_batch = [
        column
        for column in batch_columns
        if column not in base_columns
    ]


    print(
        "Only in base:",
        only_base
    )

    print(
        "Only in batch:",
        only_batch
    )


    raise ValueError(
        "Base and batch master schemas do not match."
    )


print(
    "Schema check: PASS"
)


# ==================================================
# NORMALIZE HANDLES
# ==================================================

base[
    "Instagram_Handle"
] = (
    base[
        "Instagram_Handle"
    ]
    .astype(str)
    .str.strip()
    .str.lower()
)


batch[
    "Instagram_Handle"
] = (
    batch[
        "Instagram_Handle"
    ]
    .astype(str)
    .str.strip()
    .str.lower()
)


# ==================================================
# CHECK DUPLICATES WITHIN EACH FILE
# ==================================================

base_duplicates = (
    base[
        "Instagram_Handle"
    ]
    .duplicated()
    .sum()
)


batch_duplicates = (
    batch[
        "Instagram_Handle"
    ]
    .duplicated()
    .sum()
)


if base_duplicates > 0:

    raise ValueError(
        f"Base master contains "
        f"{base_duplicates} duplicate handles."
    )


if batch_duplicates > 0:

    raise ValueError(
        f"Batch master contains "
        f"{batch_duplicates} duplicate handles."
    )


# ==================================================
# CHECK OVERLAP BETWEEN OLD MASTER AND NEW BATCH
# ==================================================

base_handles = set(
    base[
        "Instagram_Handle"
    ]
)

batch_handles = set(
    batch[
        "Instagram_Handle"
    ]
)


overlap = sorted(
    base_handles
    &
    batch_handles
)


if overlap:

    print(
        "\nOVERLAPPING HANDLES:"
    )

    for username in overlap:

        print(
            " -",
            username
        )


    raise ValueError(
        "New batch contains accounts already "
        "present in the cumulative master."
    )


print(
    "Cross-file duplicate check: PASS"
)


# ==================================================
# MERGE
# ==================================================

combined = pd.concat(
    [
        base,
        batch
    ],
    ignore_index=True
)


# ==================================================
# OUTPUT NAME
# ==================================================

total_rows = len(
    combined
)


OUTPUT_CSV = (
    f"phase1_master_{total_rows}.csv"
)

OUTPUT_XLSX = (
    f"phase1_master_{total_rows}.xlsx"
)


# ==================================================
# VALIDATION
# ==================================================

print("\n====================================")
print("VALIDATION")
print("====================================")


print(
    "Rows:",
    len(combined)
)


print(
    "Unique handles:",
    combined[
        "Instagram_Handle"
    ].nunique()
)


print(
    "Duplicate handles:",
    combined[
        "Instagram_Handle"
    ].duplicated().sum()
)


print(
    "Followers >= 1M:",
    (
        combined[
            "Followers"
        ]
        >= 1_000_000
    ).sum()
)


print(
    "Missing engagement:",
    combined[
        "Engagement_Rate_Percent"
    ].isna().sum()
)


print(
    "Missing posting frequency:",
    combined[
        "Posting_Frequency_Est_Posts_Per_Month"
    ].isna().sum()
)


print(
    "Missing themes:",
    combined[
        "Content_Themes"
    ].isna().sum()
)


print(
    "Missing automation:",
    combined[
        "Automation_Usage"
    ].isna().sum()
)


# ==================================================
# HARD VALIDATION
# ==================================================

if (
    len(combined)
    != combined[
        "Instagram_Handle"
    ].nunique()
):
    raise ValueError(
        "Validation failed: duplicate handles."
    )


if (
    combined[
        "Followers"
    ]
    >= 1_000_000
).any():
    raise ValueError(
        "Validation failed: account >= 1M followers."
    )


required_columns = [
    "Engagement_Rate_Percent",
    "Posting_Frequency_Est_Posts_Per_Month",
    "Content_Themes",
    "Automation_Usage"
]


for column in required_columns:

    if combined[
        column
    ].isna().any():

        raise ValueError(
            f"Validation failed: "
            f"missing values in {column}"
        )


# ==================================================
# SAVE
# ==================================================

combined.to_csv(
    OUTPUT_CSV,
    index=False
)


combined.to_excel(
    OUTPUT_XLSX,
    index=False
)


print("\nFiles saved:")

print(
    OUTPUT_CSV
)

print(
    OUTPUT_XLSX
)


print("\n====================================")
print("CUMULATIVE MASTER COMPLETE")
print("====================================")