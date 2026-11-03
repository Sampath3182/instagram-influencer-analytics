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
# Example:
#
# python .\collect_profiles.py batch_02
#
# Optional:
#
# python .\collect_profiles.py batch_02 --limit 5
# ==================================================

parser = argparse.ArgumentParser()

parser.add_argument(
    "batch_id"
)

parser.add_argument(
    "--limit",
    type=int,
    default=10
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

os.makedirs(
    BATCH_FOLDER,
    exist_ok=True
)

OUTPUT_FILE = os.path.join(
    BATCH_FOLDER,
    "profiles.csv"
)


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
                float(value[:-1])
                * 1_000
            )

        if value.endswith("M"):

            return int(
                float(value[:-1])
                * 1_000_000
            )

        if value.endswith("B"):

            return int(
                float(value[:-1])
                * 1_000_000_000
            )

        return int(
            float(value)
        )

    except ValueError:

        return None


def upsert_profile(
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
            new_row[
                "Instagram Handle"
            ]
        )
        .strip()
        .lower()
    )

    existing = existing[
        existing[
            "Instagram Handle"
        ]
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
# LOAD QUEUE
# ==================================================

queue = pd.read_csv(
    QUEUE_FILE
)

queue["username"] = (
    queue["username"]
    .astype(str)
    .str.strip()
    .str.lower()
)


# ==================================================
# ONLY THIS BATCH + PENDING PROFILES
# ==================================================

pending = queue[
    (
        queue["batch_id"]
        == BATCH_ID
    )
    &
    (
        queue["dataset_status"]
        == "Pending Profile Check"
    )
].copy()


run_batch = pending.head(
    BATCH_SIZE
)


print("\n====================================")
print("PROFILE COLLECTION")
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
        "\nNo pending profiles."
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
# EXISTING OUTPUT
# ==================================================

if os.path.exists(
    OUTPUT_FILE
):

    profiles = pd.read_csv(
        OUTPUT_FILE
    )

else:

    profiles = pd.DataFrame()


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
    # PROCESS
    # ==================================================

    for number, (_, row) in enumerate(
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

        category = row[
            "category"
        ]

        profile_url = (
            "https://www.instagram.com/"
            f"{username}/"
        )


        print("\n====================================")
        print(
            f"PROFILE {number}/"
            f"{len(run_batch)}"
        )
        print(username)
        print("====================================")


        try:

            driver.get(
                profile_url
            )

            time.sleep(3)


            # ==========================================
            # PAGE TEXT CHECKS
            # ==========================================

            body_text = ""

            try:

                body_text = (
                    driver
                    .find_element(
                        By.TAG_NAME,
                        "body"
                    )
                    .text
                    .lower()
                )

            except Exception:

                pass


            # Account unavailable / removed
            unavailable = (
                "sorry, this page isn't available"
                in body_text

                or

                "page isn't available"
                in body_text
            )


            if unavailable:

                mask = (
                    queue["username"]
                    == username
                )


                queue.loc[
                    mask,
                    "profile_status"
                ] = "Unavailable"


                queue.loc[
                    mask,
                    "eligibility_status"
                ] = "Unknown"


                queue.loc[
                    mask,
                    "dataset_status"
                ] = "Rejected - Profile Unavailable"


                queue.loc[
                    mask,
                    "notes"
                ] = (
                    "Instagram profile unavailable "
                    "during collection."
                )


                queue.to_csv(
                    QUEUE_FILE,
                    index=False
                )


                print(
                    "Status: Profile Unavailable"
                )

                continue


            is_private = (
                "this account is private"
                in body_text
            )


            # ==========================================
            # META DESCRIPTION
            # ==========================================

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


            page_title = (
                driver.title
                or ""
            )


            # ==========================================
            # DISPLAY NAME / USERNAME
            # ==========================================

            title_match = re.search(
                r"(.+?) \(@([^)]+)\)",
                page_title
            )


            if title_match:

                display_name = (
                    title_match
                    .group(1)
                    .strip()
                )

                extracted_username = (
                    title_match
                    .group(2)
                    .strip()
                    .lower()
                )

            else:

                display_name = username

                extracted_username = username


            # ==========================================
            # FOLLOWERS
            # ==========================================

            followers_match = re.search(
                r"([\d,.]+[KMB]?)\s+Followers",
                description,
                re.IGNORECASE
            )


            followers = None


            if followers_match:

                followers = convert_count(
                    followers_match.group(1)
                )


            # ==========================================
            # FOLLOWING
            # ==========================================

            following_match = re.search(
                r"([\d,.]+[KMB]?)\s+Following",
                description,
                re.IGNORECASE
            )


            following = None


            if following_match:

                following = convert_count(
                    following_match.group(1)
                )


            # ==========================================
            # POSTS
            # ==========================================

            posts_match = re.search(
                r"([\d,.]+[KMB]?)\s+Posts",
                description,
                re.IGNORECASE
            )


            total_posts = None


            if posts_match:

                total_posts = convert_count(
                    posts_match.group(1)
                )


            # ==========================================
            # BIO
            # ==========================================

            bio = None


            if " on Instagram:" in description:

                bio = description.split(
                    " on Instagram:",
                    1
                )[1]

                bio = (
                    bio
                    .strip()
                    .strip('"')
                )


            # ==========================================
            # STATUS RULES
            # ==========================================

            if (
                followers is not None
                and followers >= 1_000_000
            ):

                eligibility = (
                    "Ineligible - 1M+"
                )

                profile_status = (
                    "Collected"
                )

                dataset_status = (
                    "Rejected - 1M+"
                )


            elif is_private:

                if followers is None:

                    eligibility = "Unknown"

                else:

                    eligibility = (
                        "Eligible by Followers"
                    )


                profile_status = (
                    "Private Account"
                )

                dataset_status = (
                    "Rejected - Private"
                )


            elif followers is None:

                eligibility = "Unknown"

                profile_status = (
                    "Follower Count Missing"
                )

                dataset_status = (
                    "Needs Manual Review"
                )


            else:

                eligibility = "Eligible"

                profile_status = "Collected"

                dataset_status = (
                    "Pending Engagement"
                )


            # ==========================================
            # PROFILE ROW
            # ==========================================

            profile_row = {

                "Batch_ID":
                    BATCH_ID,

                "Name / Username":
                    display_name,

                "Instagram Handle":
                    extracted_username,

                "Number of Followers":
                    followers,

                "Following":
                    following,

                "Total Posts":
                    total_posts,

                "Category / Niche":
                    category,

                "Bio":
                    bio,

                "Profile_URL":
                    profile_url,

                "Eligibility":
                    eligibility,

                "Status":
                    profile_status,

                "Is_Private":
                    is_private
            }


            profiles = upsert_profile(
                profiles,
                profile_row
            )


            profiles.to_csv(
                OUTPUT_FILE,
                index=False
            )


            # ==========================================
            # UPDATE QUEUE
            # ==========================================

            mask = (
                queue["username"]
                == username
            )


            queue.loc[
                mask,
                "profile_status"
            ] = profile_status


            queue.loc[
                mask,
                "eligibility_status"
            ] = eligibility


            queue.loc[
                mask,
                "dataset_status"
            ] = dataset_status


            queue.loc[
                mask,
                "notes"
            ] = (
                f"Profile collected. "
                f"Followers={followers}; "
                f"Private={is_private}."
            )


            queue.to_csv(
                QUEUE_FILE,
                index=False
            )


            print(
                "Name:",
                display_name
            )

            print(
                "Followers:",
                followers
            )

            print(
                "Following:",
                following
            )

            print(
                "Posts:",
                total_posts
            )

            print(
                "Private:",
                is_private
            )

            print(
                "Eligibility:",
                eligibility
            )

            print(
                "Next status:",
                dataset_status
            )


        # ==================================================
        # BROWSER SESSION DIED
        # ==================================================

        except InvalidSessionIdException as error:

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


            queue.loc[
                mask,
                "retry_count"
            ] = (
                pd.to_numeric(
                    queue.loc[
                        mask,
                        "retry_count"
                    ],
                    errors="coerce"
                )
                .fillna(0)
                + 1
            )


            # Keep it pending so next run
            # automatically retries it.
            queue.loc[
                mask,
                "profile_status"
            ] = (
                "Retry - Technical Failure"
            )


            queue.loc[
                mask,
                "dataset_status"
            ] = (
                "Pending Profile Check"
            )


            queue.loc[
                mask,
                "notes"
            ] = (
                "Browser session disconnected "
                "during profile collection."
            )


            queue.to_csv(
                QUEUE_FILE,
                index=False
            )


            fatal_browser_error = True

            break


        # ==================================================
        # NORMAL PAGE TIMEOUT
        # ==================================================

        except TimeoutException as error:

            print(
                "PROFILE TIMEOUT:",
                str(error)[:150]
            )


            mask = (
                queue["username"]
                == username
            )


            queue.loc[
                mask,
                "retry_count"
            ] = (
                pd.to_numeric(
                    queue.loc[
                        mask,
                        "retry_count"
                    ],
                    errors="coerce"
                )
                .fillna(0)
                + 1
            )


            queue.loc[
                mask,
                "profile_status"
            ] = "Failed"


            queue.loc[
                mask,
                "dataset_status"
            ] = "Profile Failed"


            queue.loc[
                mask,
                "notes"
            ] = (
                "Profile metadata timed out."
            )


            queue.to_csv(
                QUEUE_FILE,
                index=False
            )


        # ==================================================
        # OTHER WEBDRIVER ERROR
        # ==================================================

        except WebDriverException as error:

            message = str(
                error
            ).lower()


            if (
                "invalid session id"
                in message

                or

                "disconnected"
                in message

                or

                "not connected to devtools"
                in message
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


                queue.loc[
                    mask,
                    "retry_count"
                ] = (
                    pd.to_numeric(
                        queue.loc[
                            mask,
                            "retry_count"
                        ],
                        errors="coerce"
                    )
                    .fillna(0)
                    + 1
                )


                queue.loc[
                    mask,
                    "profile_status"
                ] = (
                    "Retry - Technical Failure"
                )


                queue.loc[
                    mask,
                    "dataset_status"
                ] = (
                    "Pending Profile Check"
                )


                queue.loc[
                    mask,
                    "notes"
                ] = (
                    "Browser session disconnected "
                    "during profile collection."
                )


                queue.to_csv(
                    QUEUE_FILE,
                    index=False
                )


                fatal_browser_error = True

                break


            else:

                print(
                    "WEBDRIVER ERROR:",
                    str(error)[:150]
                )


        except Exception as error:

            print(
                "FAILED:",
                str(error)[:200]
            )


            mask = (
                queue["username"]
                == username
            )


            queue.loc[
                mask,
                "retry_count"
            ] = (
                pd.to_numeric(
                    queue.loc[
                        mask,
                        "retry_count"
                    ],
                    errors="coerce"
                )
                .fillna(0)
                + 1
            )


            queue.loc[
                mask,
                "profile_status"
            ] = "Failed"


            queue.loc[
                mask,
                "dataset_status"
            ] = "Profile Failed"


            queue.loc[
                mask,
                "notes"
            ] = (
                "Profile metadata collection failed."
            )


            queue.to_csv(
                QUEUE_FILE,
                index=False
            )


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
print("PROFILE RUN COMPLETE")
print("====================================")


if os.path.exists(
    OUTPUT_FILE
):

    saved_profiles = pd.read_csv(
        OUTPUT_FILE
    )

    print(
        "Profiles saved:",
        len(saved_profiles)
    )


print("\nBatch queue status:")

print(
    batch_queue[
        "dataset_status"
    ].value_counts()
)


print(
    "\nSaved:",
    OUTPUT_FILE
)


if fatal_browser_error:

    print(
        "\nBrowser session failed."
    )

    print(
        "Completed accounts were preserved."
    )

    print(
        "Run the same command again to resume."
    )