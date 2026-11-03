import argparse
import os
import re
import pandas as pd


# ==================================================
# COMMAND LINE
#
# Example:
#
# python .\append_candidates.py batch_02
#
# Optional custom input:
#
# python .\append_candidates.py batch_02 myfile.csv
# ==================================================

parser = argparse.ArgumentParser()

parser.add_argument(
    "batch_id",
    help="Example: batch_02"
)

parser.add_argument(
    "input_file",
    nargs="?",
    default=None
)

args = parser.parse_args()


BATCH_ID = (
    args.batch_id
    .strip()
    .lower()
)


# ==================================================
# VALIDATE BATCH ID
# ==================================================

if not re.fullmatch(
    r"batch_\d+",
    BATCH_ID
):

    raise ValueError(
        "batch_id must look like batch_02, batch_03, etc."
    )


BATCH_FOLDER = os.path.join(
    "batches",
    BATCH_ID
)


os.makedirs(
    BATCH_FOLDER,
    exist_ok=True
)


if args.input_file:

    INPUT_FILE = args.input_file

else:

    INPUT_FILE = os.path.join(
        BATCH_FOLDER,
        "discovery_candidates.csv"
    )


QUEUE_FILE = "candidate_accounts.csv"

AUDIT_FILE = os.path.join(
    BATCH_FOLDER,
    "candidate_append_audit.csv"
)


# ==================================================
# CHECK FILES
# ==================================================

if not os.path.exists(
    QUEUE_FILE
):

    raise FileNotFoundError(
        QUEUE_FILE
    )


if not os.path.exists(
    INPUT_FILE
):

    raise FileNotFoundError(
        INPUT_FILE
    )


# ==================================================
# LOAD
# ==================================================

queue = pd.read_csv(
    QUEUE_FILE
)

incoming = pd.read_csv(
    INPUT_FILE
)


# ==================================================
# REQUIRED COLUMNS
# ==================================================

required = {
    "username",
    "category",
    "source"
}


missing = (
    required
    - set(incoming.columns)
)


if missing:

    raise ValueError(
        f"Missing required columns: {missing}"
    )


# ==================================================
# OPTIONAL NOTES COLUMN
# ==================================================

if "notes" not in incoming.columns:

    incoming["notes"] = ""


# ==================================================
# CLEAN USERNAMES
# ==================================================

incoming["username"] = (
    incoming["username"]
    .astype(str)
    .str.strip()
    .str.lower()
)


incoming["category"] = (
    incoming["category"]
    .astype(str)
    .str.strip()
)


incoming["source"] = (
    incoming["source"]
    .astype(str)
    .str.strip()
)


# Remove blank / invalid-looking usernames
incoming = incoming[
    incoming["username"].notna()
].copy()


incoming = incoming[
    incoming["username"] != ""
].copy()


# ==================================================
# REMOVE DUPLICATES INSIDE DISCOVERY FILE
# ==================================================

input_rows_before = len(
    incoming
)


incoming = incoming.drop_duplicates(
    subset=[
        "username"
    ],
    keep="first"
)


duplicates_inside_file = (
    input_rows_before
    - len(incoming)
)


# ==================================================
# STANDARDIZE QUEUE
# ==================================================

queue["username"] = (
    queue["username"]
    .astype(str)
    .str.strip()
    .str.lower()
)


existing_usernames = set(
    queue["username"]
)


# ==================================================
# AUDIT WHETHER EACH ACCOUNT IS NEW
# ==================================================

incoming["append_status"] = (
    incoming["username"]
    .apply(
        lambda username:
        "Already Exists"
        if username in existing_usernames
        else "Added"
    )
)


incoming["batch_id"] = (
    BATCH_ID
)


incoming.to_csv(
    AUDIT_FILE,
    index=False
)


# ==================================================
# ONLY NEW ACCOUNTS
# ==================================================

new_candidates = incoming[
    incoming["append_status"]
    == "Added"
].copy()


# ==================================================
# PREPARE NEW QUEUE ROWS
# ==================================================

new_rows = pd.DataFrame()


new_rows["username"] = (
    new_candidates["username"]
)

new_rows["category"] = (
    new_candidates["category"]
)

new_rows["source"] = (
    new_candidates["source"]
)


new_rows["discovery_status"] = (
    "Discovered"
)

new_rows["profile_status"] = (
    "Pending"
)

new_rows["eligibility_status"] = (
    "Unknown"
)

new_rows["engagement_status"] = (
    "Not Started"
)

new_rows["dataset_status"] = (
    "Pending Profile Check"
)

new_rows["retry_count"] = 0

new_rows["notes"] = (
    new_candidates["notes"]
)

new_rows["batch_id"] = (
    BATCH_ID
)


# If queue already contains the engagement retry
# column, initialize it for new accounts too.
if "engagement_retry_count" in queue.columns:

    new_rows[
        "engagement_retry_count"
    ] = 0


# ==================================================
# MATCH QUEUE STRUCTURE
# ==================================================

for column in queue.columns:

    if column not in new_rows.columns:

        new_rows[column] = pd.NA


# If new structure contains something queue
# does not yet have, add that column to queue.
for column in new_rows.columns:

    if column not in queue.columns:

        queue[column] = pd.NA


# Same column order
new_rows = new_rows[
    queue.columns
]


# ==================================================
# APPEND
# ==================================================

before_count = len(
    queue
)


combined = pd.concat(
    [
        queue,
        new_rows
    ],
    ignore_index=True
)


# Safety dedupe
combined = combined.drop_duplicates(
    subset=[
        "username"
    ],
    keep="first"
)


after_count = len(
    combined
)


# ==================================================
# SAVE QUEUE
# ==================================================

combined.to_csv(
    QUEUE_FILE,
    index=False
)


# ==================================================
# VALIDATION
# ==================================================

print("\n====================================")
print("CANDIDATE APPEND COMPLETE")
print("====================================")

print(
    "Batch:",
    BATCH_ID
)

print(
    "Discovery rows:",
    input_rows_before
)

print(
    "Duplicates inside discovery file:",
    duplicates_inside_file
)

print(
    "Already existed in queue:",
    (
        incoming["append_status"]
        == "Already Exists"
    ).sum()
)

print(
    "New accounts added:",
    len(new_rows)
)

print(
    "Queue before:",
    before_count
)

print(
    "Queue after:",
    after_count
)

print(
    "Unique usernames:",
    combined[
        "username"
    ].nunique()
)

print(
    "Queue duplicates:",
    combined[
        "username"
    ]
    .duplicated()
    .sum()
)


print("\nBatch distribution:")

print(
    combined[
        "batch_id"
    ].value_counts()
)


print(
    "\nAudit saved:",
    AUDIT_FILE
)