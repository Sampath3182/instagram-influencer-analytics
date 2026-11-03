import argparse
import os
import re
import unicodedata
from collections import Counter

import pandas as pd


# ==================================================
# COMMAND LINE
#
# Example:
#
# python .\clean_hashtags.py batch_02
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

BATCH_FOLDER = os.path.join(
    "batches",
    BATCH_ID
)

INPUT_FILE = os.path.join(
    BATCH_FOLDER,
    "hashtags.csv"
)

OUTPUT_FILE = os.path.join(
    BATCH_FOLDER,
    "cleaned_hashtags.csv"
)


# ==================================================
# GENERIC / LOW-INFORMATION HASHTAGS
# ==================================================

GENERIC_TAGS = {

    # Instagram / platform
    "instagram",
    "instagood",
    "instadaily",
    "reels",
    "reel",
    "reelsinstagram",
    "instagramreels",
    "reelitfeelit",
    "explore",
    "explorepage",

    # Generic growth / discovery
    "viral",
    "viralreels",
    "viralvideo",
    "viralvideos",
    "trending",
    "trendingreels",
    "trendingnow",
    "trend",
    "trends",
    "foryou",
    "foryoupage",

    # Generic engagement bait
    "like",
    "likes",
    "like4like",
    "likeforlike",
    "follow",
    "followme",
    "followforfollow",
    "share",
    "comment",

    # Generic post labels
    "newpost",
    "post",
    "photo",
    "video",

    # Very broad / low-information
    "love",
    "fun",
    "goodvibes",
    "goodvibesonly",
    "vibes",
    "relatable"
}


# ==================================================
# NORMALIZATION
# ==================================================

def normalize_tag(tag):

    if pd.isna(tag):
        return None

    tag = str(
        tag
    ).strip()


    if not tag:
        return None


    # Normalize full-width / stylized Unicode text
    tag = unicodedata.normalize(
        "NFKC",
        tag
    )


    tag = (
        tag
        .lower()
        .strip()
    )


    if tag.startswith("#"):
        tag = tag[1:]


    tag = tag.strip()


    if not tag:
        return None


    return tag


# ==================================================
# DECIDE WHETHER A TAG IS NOISE
# ==================================================

def is_noise(tag):

    if not tag:
        return True


    # ----------------------------------------------
    # Known generic tags
    # ----------------------------------------------

    if tag in GENERIC_TAGS:
        return True


    # ----------------------------------------------
    # fyp / fypppp / fypシ etc.
    # ----------------------------------------------

    if tag.startswith("fyp"):
        return True


    # Some shortened variants
    if tag in {
        "fy",
        "fp"
    }:
        return True


    # ----------------------------------------------
    # Trending variants
    # ----------------------------------------------

    if (
        "trendingreel" in tag
        or
        "trendingvideo" in tag
        or
        "viralreel" in tag
        or
        "viralinstagram" in tag
    ):
        return True


    # ----------------------------------------------
    # Generic reel variants
    # ----------------------------------------------

    if (
        tag.startswith("reels")
        and len(tag) <= 25
    ):
        return True


    # ----------------------------------------------
    # Excessively long spam-style hashtag
    # ----------------------------------------------

    if len(tag) > 45:
        return True


    return False


# ==================================================
# LOAD
# ==================================================

data = pd.read_csv(
    INPUT_FILE
)


data["username"] = (
    data["username"]
    .astype(str)
    .str.strip()
    .str.lower()
)


print("\n====================================")
print("HASHTAG CLEANING")
print("====================================")

print(
    "Batch:",
    BATCH_ID
)

print(
    "Input rows:",
    len(data)
)


# ==================================================
# CLEAN
# ==================================================

results = []


for _, row in data.iterrows():

    username = row[
        "username"
    ]


    raw_value = row.get(
        "all_hashtags",
        ""
    )


    if pd.isna(
        raw_value
    ):
        raw_value = ""


    # Raw file stores hashtags separated by ;
    raw_tags = [

        tag.strip()

        for tag in str(
            raw_value
        ).split(";")

        if tag.strip()
    ]


    normalized_tags = []


    for tag in raw_tags:

        normalized = normalize_tag(
            tag
        )

        if normalized:

            normalized_tags.append(
                normalized
            )


    # ----------------------------------------------
    # Remove generic/noise hashtags
    # ----------------------------------------------

    useful_tags = [

        tag

        for tag in normalized_tags

        if not is_noise(
            tag
        )
    ]


    # ----------------------------------------------
    # Count useful hashtags
    # ----------------------------------------------

    useful_counts = Counter(
        useful_tags
    )


    top_cleaned = [

        "#" + tag

        for tag, count

        in useful_counts.most_common(
            10
        )
    ]


    unique_cleaned = [

        "#" + tag

        for tag in dict.fromkeys(
            useful_tags
        )
    ]


    # ----------------------------------------------
    # Repetition index
    #
    # Example:
    # 20 useful occurrences,
    # most common tag used 10 times
    # => 0.50
    # ----------------------------------------------

    if useful_tags:

        highest_count = max(
            useful_counts.values()
        )


        repetition_index = round(
            highest_count
            / len(useful_tags),
            3
        )


        status = (
            "Useful Hashtags Available"
        )

    else:

        repetition_index = 0.0

        status = (
            "No Useful Hashtags"
        )


    results.append({

        "username":
            username,

        "raw_hashtag_occurrences":
            len(normalized_tags),

        "cleaned_hashtag_occurrences":
            len(useful_tags),

        "cleaned_unique_count":
            len(
                set(
                    useful_tags
                )
            ),

        "top_cleaned_hashtags":
            "; ".join(
                top_cleaned
            ),

        "cleaned_hashtags":
            "; ".join(
                unique_cleaned
            ),

        "hashtag_repetition_index":
            repetition_index,

        "status":
            status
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
# VALIDATION
# ==================================================

print("\nResults:")

print(
    results_df[
        [
            "username",
            "raw_hashtag_occurrences",
            "cleaned_hashtag_occurrences",
            "cleaned_unique_count",
            "top_cleaned_hashtags",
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
    "Duplicate usernames:",
    results_df[
        "username"
    ].duplicated().sum()
)


print(
    "\nSaved:",
    OUTPUT_FILE
)