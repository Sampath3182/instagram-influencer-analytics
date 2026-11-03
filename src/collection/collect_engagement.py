import argparse
import os
import re
import time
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
# python .\collect_engagement.py batch_02
# python .\collect_engagement.py batch_02 --limit 5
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

PROFILE_FILE = os.path.join(
    BATCH_FOLDER,
    "profiles.csv"
)

OUTPUT_FILE = os.path.join(
    BATCH_FOLDER,
    "engagement.csv"
)

AUDIT_FILE = os.path.join(
    BATCH_FOLDER,
    "engagement_posts.csv"
)


TARGET_CANDIDATES = 30
MAX_SCROLLS = 15


# ==================================================
# HELPERS
# ==================================================

def convert_count(value):

    if value is None:
        return None

    value = (
        str(value)
        .replace(",", "")
        .strip()
        .upper()
    )

    try:

        if value.endswith("K"):
            return int(
                float(value[:-1]) * 1_000
            )

        if value.endswith("M"):
            return int(
                float(value[:-1]) * 1_000_000
            )

        if value.endswith("B"):
            return int(
                float(value[:-1]) * 1_000_000_000
            )

        return int(
            float(value)
        )

    except ValueError:

        return None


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
        or
        "browser has closed the connection" in message
    )


def parse_metrics(description):

    likes = None
    comments = None


    likes_match = re.search(
        r"([\d,.]+[KMB]?)\s+likes?",
        description,
        re.IGNORECASE
    )


    if likes_match:

        likes = convert_count(
            likes_match.group(1)
        )


    comments_match = re.search(
        r"([\d,.]+[KMB]?)\s+comments?",
        description,
        re.IGNORECASE
    )


    if comments_match:

        comments = convert_count(
            comments_match.group(1)
        )


    return likes, comments


def extract_post_date(
    driver,
    description
):

    # --------------------------------------------------
    # Best source: exact <time datetime="">
    # --------------------------------------------------

    try:

        time_element = driver.find_element(
            By.CSS_SELECTOR,
            "time[datetime]"
        )

        datetime_value = (
            time_element.get_attribute(
                "datetime"
            )
        )


        if datetime_value:

            timestamp = pd.to_datetime(
                datetime_value,
                errors="coerce",
                utc=True
            )


            if pd.notna(timestamp):

                # Store as timezone-naive UTC so
                # Pandas can mix it safely with
                # date-only fallback values.
                return timestamp.tz_convert(
                    None
                )


    except Exception:

        pass


    # --------------------------------------------------
    # Fallback: meta-description calendar date
    # --------------------------------------------------

    date_match = re.search(
        r"\bon ([A-Za-z]+ \d{1,2}, \d{4}):",
        description
    )


    if date_match:

        return pd.to_datetime(
            date_match.group(1),
            errors="coerce"
        )


    return pd.NaT


def upsert_summary(
    existing,
    row
):

    new_df = pd.DataFrame(
        [row]
    )


    if existing.empty:
        return new_df


    username = str(
        row["username"]
    ).lower()


    existing = existing[
        existing["username"]
        .astype(str)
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

profiles = pd.read_csv(
    PROFILE_FILE
)


queue["username"] = (
    queue["username"]
    .astype(str)
    .str.strip()
    .str.lower()
)


profiles[
    "Instagram Handle"
] = (
    profiles[
        "Instagram Handle"
    ]
    .astype(str)
    .str.strip()
    .str.lower()
)


# ==================================================
# ONLY THIS BATCH + PENDING ENGAGEMENT
# ==================================================

pending = queue[
    (
        queue["batch_id"]
        == BATCH_ID
    )
    &
    (
        queue["dataset_status"]
        == "Pending Engagement"
    )
].copy()


run_batch = pending.head(
    BATCH_SIZE
)


print("\n====================================")
print("ENGAGEMENT COLLECTION")
print("====================================")

print(
    "Batch:",
    BATCH_ID
)

print(
    "Total pending:",
    len(pending)
)

print(
    "Processing this run:",
    len(run_batch)
)


if run_batch.empty:

    print(
        "\nNo pending engagement accounts."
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
# EXISTING OUTPUTS
# ==================================================

if os.path.exists(
    OUTPUT_FILE
):

    summary_df = pd.read_csv(
        OUTPUT_FILE
    )

else:

    summary_df = pd.DataFrame()


if os.path.exists(
    AUDIT_FILE
):

    audit_df = pd.read_csv(
        AUDIT_FILE
    )

else:

    audit_df = pd.DataFrame()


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

    for account_number, (_, queue_row) in enumerate(
        run_batch.iterrows(),
        start=1
    ):

        username = (
            str(
                queue_row["username"]
            )
            .strip()
            .lower()
        )


        print("\n====================================")

        print(
            f"ACCOUNT {account_number}/"
            f"{len(run_batch)}"
        )

        print(
            username
        )

        print(
            "===================================="
        )


        # --------------------------------------------------
        # PROFILE DATA
        # --------------------------------------------------

        profile_row = profiles[
            profiles[
                "Instagram Handle"
            ]
            == username
        ]


        if profile_row.empty:

            print(
                "Profile row missing."
            )

            mask = (
                queue["username"]
                == username
            )


            queue.loc[
                mask,
                "engagement_status"
            ] = "Profile Data Missing"


            queue.loc[
                mask,
                "dataset_status"
            ] = "Needs Manual Review"


            queue.to_csv(
                QUEUE_FILE,
                index=False
            )

            continue


        followers = profile_row[
            "Number of Followers"
        ].iloc[0]


        category = profile_row[
            "Category / Niche"
        ].iloc[0]


        print(
            "Followers:",
            followers
        )


        # --------------------------------------------------
        # Remove any partial audit from a previous
        # technical attempt for this account.
        # --------------------------------------------------

        if not audit_df.empty:

            audit_df = audit_df[
                audit_df["username"]
                .astype(str)
                .str.lower()
                != username
            ].copy()


            audit_df.to_csv(
                AUDIT_FILE,
                index=False
            )


        account_audit_rows = []


        try:

            # ==================================================
            # PROFILE PAGE
            # ==================================================

            profile_url = (
                "https://www.instagram.com/"
                f"{username}/"
            )


            driver.get(
                profile_url
            )


            time.sleep(4)


            # ==================================================
            # COLLECT CANDIDATE URLs
            # ==================================================

            candidate_urls = []


            for scroll_number in range(
                MAX_SCROLLS
            ):

                urls = driver.execute_script(
                    """
                    return Array.from(
                        document.querySelectorAll(
                            'a[href*="/p/"], a[href*="/reel/"]'
                        )
                    ).map(a => a.href);
                    """
                )


                for url in urls:

                    if (
                        url
                        and url not in candidate_urls
                    ):

                        candidate_urls.append(
                            url
                        )


                print(
                    f"Scroll {scroll_number + 1}: "
                    f"{len(candidate_urls)} candidates"
                )


                if (
                    len(candidate_urls)
                    >= TARGET_CANDIDATES
                ):

                    break


                driver.execute_script(
                    "window.scrollTo("
                    "0, document.body.scrollHeight"
                    ");"
                )


                time.sleep(2)


            print(
                "Candidate URLs found:",
                len(candidate_urls)
            )


            # ==================================================
            # PROCESS CANDIDATE POSTS
            # ==================================================

            for candidate_order, post_url in enumerate(
                candidate_urls,
                start=1
            ):

                print(
                    f"Post {candidate_order}/"
                    f"{len(candidate_urls)}"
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


                    likes, comments = (
                        parse_metrics(
                            description
                        )
                    )


                    post_date = (
                        extract_post_date(
                            driver,
                            description
                        )
                    )


                    if pd.notna(
                        post_date
                    ):

                        date_status = (
                            "Date Available"
                        )

                    else:

                        date_status = (
                            "Date Missing"
                        )


                    if (
                        likes is not None
                        and comments is not None
                    ):

                        metric_status = (
                            "Metrics Available"
                        )

                    else:

                        metric_status = (
                            "Metrics Missing"
                        )


                    post_result = {

                        "username":
                            username,

                        "candidate_order":
                            candidate_order,

                        "post_url":
                            post_url,

                        "post_date":
                            post_date,

                        "likes":
                            likes,

                        "comments":
                            comments,

                        "date_status":
                            date_status,

                        "metric_status":
                            metric_status
                    }


                except WebDriverException as error:

                    if browser_session_lost(
                        error
                    ):

                        raise


                    print(
                        "Post WebDriver error:",
                        str(error)[:150]
                    )


                    post_result = {

                        "username":
                            username,

                        "candidate_order":
                            candidate_order,

                        "post_url":
                            post_url,

                        "post_date":
                            None,

                        "likes":
                            None,

                        "comments":
                            None,

                        "date_status":
                            "Failed",

                        "metric_status":
                            "Failed"
                    }


                except TimeoutException as error:

                    print(
                        "Post timeout:",
                        str(error)[:120]
                    )


                    post_result = {

                        "username":
                            username,

                        "candidate_order":
                            candidate_order,

                        "post_url":
                            post_url,

                        "post_date":
                            None,

                        "likes":
                            None,

                        "comments":
                            None,

                        "date_status":
                            "Failed",

                        "metric_status":
                            "Failed"
                    }


                except Exception as error:

                    print(
                        "Post failed:",
                        str(error)[:150]
                    )


                    post_result = {

                        "username":
                            username,

                        "candidate_order":
                            candidate_order,

                        "post_url":
                            post_url,

                        "post_date":
                            None,

                        "likes":
                            None,

                        "comments":
                            None,

                        "date_status":
                            "Failed",

                        "metric_status":
                            "Failed"
                    }


                account_audit_rows.append(
                    post_result
                )


                # ------------------------------------------
                # SAVE AUDIT AFTER EVERY POST
                # ------------------------------------------

                account_audit_df = pd.DataFrame(
                    account_audit_rows
                )


                if audit_df.empty:

                    combined_audit = (
                        account_audit_df
                    )

                else:

                    combined_audit = pd.concat(
                        [
                            audit_df,
                            account_audit_df
                        ],
                        ignore_index=True
                    )


                combined_audit.to_csv(
                    AUDIT_FILE,
                    index=False
                )


                time.sleep(2)


            # ==================================================
            # ANALYZE NEWEST 10 DATED POSTS
            # ==================================================

            account_df = pd.DataFrame(
                account_audit_rows
            )


            if account_df.empty:

                dated_posts = pd.DataFrame()

            else:

                account_df[
                    "post_date"
                ] = pd.to_datetime(
                    account_df[
                        "post_date"
                    ],
                    errors="coerce",
                    format="mixed"
                )


                dated_posts = (
                    account_df
                    .dropna(
                        subset=[
                            "post_date"
                        ]
                    )
                    .sort_values(
                        by=[
                            "post_date",
                            "candidate_order"
                        ],
                        ascending=[
                            False,
                            True
                        ]
                    )
                )


            latest_10 = dated_posts.head(
                10
            )


            latest_posts_found = len(
                latest_10
            )


            # ==================================================
            # CALCULATE ENGAGEMENT
            # ==================================================

            if latest_posts_found < 10:

                missing_metric_posts = None

                avg_likes = None

                avg_comments = None

                engagement_rate = None

                final_status = (
                    "Insufficient Recent Posts"
                )


            else:

                missing_metric_posts = (
                    latest_10[
                        [
                            "likes",
                            "comments"
                        ]
                    ]
                    .isna()
                    .any(
                        axis=1
                    )
                    .sum()
                )


                if missing_metric_posts == 0:

                    avg_likes = (
                        latest_10[
                            "likes"
                        ].mean()
                    )


                    avg_comments = (
                        latest_10[
                            "comments"
                        ].mean()
                    )


                    engagement_rate = (
                        (
                            avg_likes
                            + avg_comments
                        )
                        / followers
                    ) * 100


                    engagement_rate = round(
                        engagement_rate,
                        2
                    )


                    final_status = (
                        "Complete"
                    )


                else:

                    avg_likes = None

                    avg_comments = None

                    engagement_rate = None

                    final_status = (
                        "Incomplete - Missing Metrics "
                        "on Recent 10"
                    )


            # ==================================================
            # SUMMARY ROW
            # ==================================================

            summary_row = {

                "username":
                    username,

                "category":
                    category,

                "followers":
                    followers,

                "candidates_found":
                    len(candidate_urls),

                "dated_posts_found":
                    len(dated_posts),

                "latest_posts_used":
                    latest_posts_found,

                "missing_metric_posts_recent10":
                    missing_metric_posts,

                "avg_likes_10":
                    round(
                        avg_likes,
                        2
                    )
                    if avg_likes is not None
                    else None,

                "avg_comments_10":
                    round(
                        avg_comments,
                        2
                    )
                    if avg_comments is not None
                    else None,

                "engagement_rate":
                    engagement_rate,

                "status":
                    final_status
            }


            summary_df = upsert_summary(
                summary_df,
                summary_row
            )


            summary_df.to_csv(
                OUTPUT_FILE,
                index=False
            )


            # Commit completed audit
            audit_df = pd.read_csv(
                AUDIT_FILE
            )


            # ==================================================
            # UPDATE QUEUE
            # ==================================================

            mask = (
                queue["username"]
                == username
            )


            queue.loc[
                mask,
                "engagement_status"
            ] = final_status


            if final_status == "Complete":

                queue.loc[
                    mask,
                    "dataset_status"
                ] = (
                    "Engagement Complete"
                )

            else:

                queue.loc[
                    mask,
                    "dataset_status"
                ] = (
                    "Engagement Incomplete"
                )


            queue.loc[
                mask,
                "notes"
            ] = (
                f"Engagement check: "
                f"{final_status}. "
                f"Candidates="
                f"{len(candidate_urls)}, "
                f"Recent posts="
                f"{latest_posts_found}."
            )


            queue.to_csv(
                QUEUE_FILE,
                index=False
            )


            print("\n--- RESULT ---")

            print(
                "Candidates:",
                len(candidate_urls)
            )

            print(
                "Newest dated posts:",
                latest_posts_found
            )

            print(
                "Missing metrics in newest 10:",
                missing_metric_posts
            )

            print(
                "Engagement:",
                engagement_rate
            )

            print(
                "Status:",
                final_status
            )


        # ==================================================
        # TECHNICAL BROWSER FAILURE
        # ==================================================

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
                    queue["username"]
                    == username
                )


                # Technical browser failure does not consume retry_count.


                queue.loc[
                    mask,
                    "engagement_status"
                ] = (
                    "Retry - Technical Failure"
                )


                # Important:
                # leave it pending so next run retries it.
                queue.loc[
                    mask,
                    "dataset_status"
                ] = (
                    "Pending Engagement"
                )


                queue.loc[
                    mask,
                    "notes"
                ] = (
                    "Browser session disconnected "
                    "during engagement collection."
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


batch_queue = queue[
    queue["batch_id"]
    == BATCH_ID
]


print("\n====================================")
print("ENGAGEMENT RUN COMPLETE")
print("====================================")


if os.path.exists(
    OUTPUT_FILE
):

    final_df = pd.read_csv(
        OUTPUT_FILE
    )


    print(
        final_df[
            [
                "username",
                "followers",
                "candidates_found",
                "latest_posts_used",
                "missing_metric_posts_recent10",
                "engagement_rate",
                "status"
            ]
        ].to_string(
            index=False
        )
    )


print("\nBatch queue status:")

print(
    batch_queue[
        "dataset_status"
    ].value_counts()
)


print(
    "\nSummary saved:",
    OUTPUT_FILE
)

print(
    "Post audit saved:",
    AUDIT_FILE
)


if fatal_browser_error:

    print(
        "\nThe browser session failed."
    )

    print(
        "Completed accounts were preserved."
    )

    print(
        "Run the same command again to resume."
    )
