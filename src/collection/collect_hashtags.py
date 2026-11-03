import argparse
import os
import re
import time
from collections import Counter

import pandas as pd

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from selenium.common.exceptions import (
    InvalidSessionIdException,
    TimeoutException,
    WebDriverException
)


# ==================================================
# COMMAND LINE
#
# Examples:
#
# python .\collect_hashtags.py batch_02
# python .\collect_hashtags.py batch_02 --limit 5
# ==================================================

parser = argparse.ArgumentParser()

parser.add_argument(
    "batch_id"
)

parser.add_argument(
    "--limit",
    type=int,
    default=5
)

args = parser.parse_args()


BATCH_ID = (
    args.batch_id
    .strip()
    .lower()
)

BATCH_SIZE = args.limit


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

ENGAGEMENT_POSTS_FILE = os.path.join(
    BATCH_FOLDER,
    "engagement_posts.csv"
)

SUMMARY_FILE = os.path.join(
    BATCH_FOLDER,
    "hashtags.csv"
)

POST_AUDIT_FILE = os.path.join(
    BATCH_FOLDER,
    "hashtag_posts.csv"
)


# ==================================================
# HELPERS
# ==================================================

def browser_session_lost(error):

    message = str(
        error
    ).lower()

    return (
        isinstance(
            error,
            InvalidSessionIdException
        )
        or
        "invalid session id" in message
        or
        "disconnected" in message
        or
        "not connected to devtools" in message
    )


def extract_hashtags(text):

    if not text:
        return []

    found = re.findall(
        r"(?<![\w#])#([\w]+)",
        text,
        flags=re.UNICODE
    )

    return [
        "#" + tag.lower()
        for tag in found
    ]


def upsert_summary(
    existing,
    new_row
):

    new_df = pd.DataFrame(
        [new_row]
    )

    if existing.empty:
        return new_df

    username = (
        str(
            new_row["username"]
        )
        .strip()
        .lower()
    )

    existing = existing[
        existing["username"]
        .astype(str)
        .str.strip()
        .str.lower()
        != username
    ]

    return pd.concat(
        [
            existing,
            new_df
        ],
        ignore_index=True
    )


# ==================================================
# LOAD DATA
# ==================================================

queue = pd.read_csv(
    QUEUE_FILE
)

engagement_posts = pd.read_csv(
    ENGAGEMENT_POSTS_FILE
)


queue["username"] = (
    queue["username"]
    .astype(str)
    .str.strip()
    .str.lower()
)


engagement_posts["username"] = (
    engagement_posts["username"]
    .astype(str)
    .str.strip()
    .str.lower()
)


engagement_posts["post_date"] = pd.to_datetime(
    engagement_posts["post_date"],
    errors="coerce",
    format="mixed"
)


# ==================================================
# QUEUE STATUS COLUMN
# ==================================================

if "hashtag_status" not in queue.columns:

    queue[
        "hashtag_status"
    ] = "Not Started"


queue[
    "hashtag_status"
] = (
    queue[
        "hashtag_status"
    ]
    .fillna(
        "Not Started"
    )
)


# ==================================================
# SUCCESSFUL ENGAGEMENT ACCOUNTS
# NOT YET COLLECTED
# ==================================================

pending = queue[
    (
        queue["batch_id"]
        == BATCH_ID
    )
    &
    (
        queue["dataset_status"]
        == "Engagement Complete"
    )
    &
    (
        queue["hashtag_status"]
        != "Collected"
    )
].copy()


run_batch = pending.head(
    BATCH_SIZE
)


print("\n====================================")
print("HASHTAG COLLECTION")
print("====================================")

print(
    "Batch:",
    BATCH_ID
)

print(
    "Accounts needing hashtags:",
    len(pending)
)

print(
    "Processing this run:",
    len(run_batch)
)


if run_batch.empty:

    print(
        "\nNo hashtag accounts pending."
    )

    raise SystemExit


print("\nAccounts:")

for username in run_batch[
    "username"
]:

    print(
        " -",
        username
    )


# ==================================================
# EXISTING OUTPUT FILES
# ==================================================

if os.path.exists(
    SUMMARY_FILE
):

    summary_df = pd.read_csv(
        SUMMARY_FILE
    )

else:

    summary_df = pd.DataFrame()


if os.path.exists(
    POST_AUDIT_FILE
):

    hashtag_posts_df = pd.read_csv(
        POST_AUDIT_FILE
    )

else:

    hashtag_posts_df = pd.DataFrame()


# ==================================================
# START CHROME
# ==================================================

options = Options()

options.add_argument(
    "--start-maximized"
)

driver = webdriver.Chrome(
    options=options
)

wait = WebDriverWait(
    driver,
    15
)


fatal_browser_error = False


try:

    # ==================================================
    # MANUAL LOGIN
    # ==================================================

    driver.get(
        "https://www.instagram.com/"
    )


    print(
        "\nLog in manually in Chrome."
    )

    print(
        "Do not put your password in this script."
    )


    input(
        "\nAfter login is complete, press Enter here..."
    )


    # ==================================================
    # PROCESS ACCOUNTS
    # ==================================================

    for account_number, (_, row) in enumerate(
        run_batch.iterrows(),
        start=1
    ):

        username = (
            str(
                row["username"]
            )
            .strip()
            .lower()
        )


        print("\n====================================")

        print(
            f"ACCOUNT {account_number}/"
            f"{len(run_batch)}"
        )

        print(username)

        print(
            "===================================="
        )


        # ==================================================
        # GET EXACT LATEST 10 POSTS FROM ENGAGEMENT AUDIT
        # ==================================================

        account_engagement_posts = (
            engagement_posts[
                engagement_posts["username"]
                == username
            ]
            .dropna(
                subset=[
                    "post_date",
                    "post_url"
                ]
            )
            .drop_duplicates(
                subset=[
                    "post_url"
                ]
            )
            .sort_values(
                by="post_date",
                ascending=False
            )
            .head(10)
            .copy()
        )


        if len(
            account_engagement_posts
        ) < 10:

            print(
                "Insufficient saved engagement posts:",
                len(account_engagement_posts)
            )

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
                "hashtag_status"
            ] = (
                "Insufficient Saved Posts"
            )

            queue.to_csv(
                QUEUE_FILE,
                index=False
            )

            continue


        # Remove old partial audit rows
        # before retrying this account.
        if not hashtag_posts_df.empty:

            hashtag_posts_df = hashtag_posts_df[
                hashtag_posts_df["username"]
                .astype(str)
                .str.lower()
                != username
            ].copy()


        account_rows = []
        all_hashtags = []
        posts_processed = 0


        try:

            for post_rank, (_, post) in enumerate(
                account_engagement_posts.iterrows(),
                start=1
            ):

                post_url = post[
                    "post_url"
                ]

                post_date = post[
                    "post_date"
                ]


                print(
                    f"Post {post_rank}/10"
                )


                try:

                    driver.get(
                        post_url
                    )


                    meta = wait.until(
                        EC.presence_of_element_located(
                            (
                                By.XPATH,
                                '//meta[@name="description"]'
                            )
                        )
                    )


                    description = (
                        meta.get_attribute(
                            "content"
                        )
                        or ""
                    )


                    hashtags = extract_hashtags(
                        description
                    )


                    all_hashtags.extend(
                        hashtags
                    )


                    posts_processed += 1


                    post_status = (
                        "Collected"
                    )


                except WebDriverException as error:

                    if browser_session_lost(
                        error
                    ):
                        raise


                    print(
                        "Post WebDriver error:",
                        str(error)[:150]
                    )


                    hashtags = []

                    post_status = (
                        "Failed"
                    )


                except TimeoutException as error:

                    print(
                        "Post timeout:",
                        str(error)[:120]
                    )


                    hashtags = []

                    post_status = (
                        "Failed"
                    )


                except Exception as error:

                    print(
                        "Post failed:",
                        str(error)[:150]
                    )


                    hashtags = []

                    post_status = (
                        "Failed"
                    )


                account_rows.append({

                    "username":
                        username,

                    "post_rank":
                        post_rank,

                    "post_url":
                        post_url,

                    "post_date":
                        post_date,

                    "hashtags":
                        "; ".join(
                            hashtags
                        ),

                    "hashtag_count":
                        len(
                            hashtags
                        ),

                    "status":
                        post_status
                })


                # ==================================================
                # SAVE AFTER EACH POST
                # ==================================================

                account_df = pd.DataFrame(
                    account_rows
                )


                if hashtag_posts_df.empty:

                    combined_posts = (
                        account_df
                    )

                else:

                    combined_posts = pd.concat(
                        [
                            hashtag_posts_df,
                            account_df
                        ],
                        ignore_index=True
                    )


                combined_posts.to_csv(
                    POST_AUDIT_FILE,
                    index=False
                )


                time.sleep(2)


            # ==================================================
            # AGGREGATE
            # ==================================================

            hashtag_counts = Counter(
                all_hashtags
            )


            top_hashtags = [
                tag
                for tag, count
                in hashtag_counts.most_common(
                    10
                )
            ]


            unique_hashtags = list(
                dict.fromkeys(
                    all_hashtags
                )
            )


            if posts_processed == 10:

                final_status = (
                    "Collected"
                )

            else:

                final_status = (
                    "Partial"
                )


            summary_row = {

                "username":
                    username,

                "posts_targeted":
                    10,

                "posts_processed":
                    posts_processed,

                "hashtag_occurrences":
                    len(
                        all_hashtags
                    ),

                "unique_hashtags_count":
                    len(
                        unique_hashtags
                    ),

                "top_hashtags":
                    "; ".join(
                        top_hashtags
                    ),

                "all_hashtags":
                    "; ".join(
                        all_hashtags
                    ),

                "status":
                    final_status
            }


            summary_df = upsert_summary(
                summary_df,
                summary_row
            )


            summary_df.to_csv(
                SUMMARY_FILE,
                index=False
            )


            hashtag_posts_df = pd.read_csv(
                POST_AUDIT_FILE
            )


            # ==================================================
            # UPDATE QUEUE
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
                "hashtag_status"
            ] = final_status


            queue.to_csv(
                QUEUE_FILE,
                index=False
            )


            print("\n--- RESULT ---")

            print(
                "Posts processed:",
                posts_processed
            )

            print(
                "Hashtag occurrences:",
                len(all_hashtags)
            )

            print(
                "Unique hashtags:",
                len(unique_hashtags)
            )

            print(
                "Top hashtags:",
                "; ".join(
                    top_hashtags
                )
                if top_hashtags
                else "None"
            )

            print(
                "Status:",
                final_status
            )


        except WebDriverException as error:

            if browser_session_lost(
                error
            ):

                print(
                    "\nBROWSER SESSION LOST:"
                )

                print(
                    str(error)[:250]
                )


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
                    "hashtag_status"
                ] = (
                    "Retry - Technical Failure"
                )


                queue.to_csv(
                    QUEUE_FILE,
                    index=False
                )


                fatal_browser_error = True

                break

            else:

                raise


        time.sleep(3)


finally:

    try:

        driver.quit()

    except Exception:

        pass


    print(
        "\nBrowser closed."
    )


# ==================================================
# FINAL SUMMARY
# ==================================================

queue = pd.read_csv(
    QUEUE_FILE
)


batch_successful = queue[
    (
        queue["batch_id"]
        == BATCH_ID
    )
    &
    (
        queue["dataset_status"]
        == "Engagement Complete"
    )
]


print("\n====================================")
print("HASHTAG RUN COMPLETE")
print("====================================")


if os.path.exists(
    SUMMARY_FILE
):

    final_summary = pd.read_csv(
        SUMMARY_FILE
    )


    print(
        final_summary[
            [
                "username",
                "posts_processed",
                "hashtag_occurrences",
                "unique_hashtags_count",
                "status"
            ]
        ].to_string(
            index=False
        )
    )


print("\nHashtag status:")

print(
    batch_successful[
        "hashtag_status"
    ].value_counts()
)


print(
    "\nSummary saved:",
    SUMMARY_FILE
)

print(
    "Post audit saved:",
    POST_AUDIT_FILE
)


if fatal_browser_error:

    print(
        "\nCompleted accounts were preserved."
    )

    print(
        "Run the same command again to resume."
    )