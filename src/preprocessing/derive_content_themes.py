import argparse
import os
import re
from collections import defaultdict

import pandas as pd


# ==================================================
# COMMAND LINE
#
# Example:
#
# python .\derive_content_themes.py batch_02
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

HASHTAG_FILE = os.path.join(
    BATCH_FOLDER,
    "cleaned_hashtags.csv"
)

OUTPUT_FILE = os.path.join(
    BATCH_FOLDER,
    "content_themes.csv"
)


# ==================================================
# THEME KEYWORDS
#
# Generic hashtags such as:
# fyp, reels, viral, trending
# are NOT used here.
# ==================================================

THEME_KEYWORDS = {

    "Business & Finance": [
        "stock",
        "sharemarket",
        "stockmarket",
        "ipo",
        "sebi",
        "orderbook",
        "finance",
        "investing",
        "investment",
        "trading",
        "business",
        "entrepreneur",
        "startup"
    ],

    "Education & Facts": [
        "math",
        "cbse",
        "english",
        "vocabulary",
        "teacher",
        "class10",
        "boardexam",
        "education",
        "learning",
        "school",
        "science",
        "facts"
    ],

    "Comedy & Entertainment": [
        "comedy",
        "standup",
        "funny",
        "meme",
        "actor",
        "movie",
        "cinema",
        "entertainment"
    ],

    "Fashion & Style": [
        "fashion",
        "saree",
        "outfit",
        "ootd",
        "style",
        "stylereels",
        "festivefashion",
        "festivelooks",
        "grwm",
        "shoppinghaul",
        "vintage",
        "salwar",
        "traditional",
        "blackoutfit"
    ],

    "Beauty & Grooming": [
        "beauty",
        "makeup",
        "haircare",
        "hairtransformation",
        "haircut",
        "newhair",
        "salon",
        "grooming",
        "hairfall"
    ],

    "Travel & Lifestyle": [
        "travel",
        "traveldiaries",
        "trip",
        "vacation",
        "tour",
        "abroad",
        "lifestyle",
        "cafe",
        "aesthetic",
        "roadtrip"
    ],

    "Health & Wellness": [
        "health",
        "wellness",
        "meditation",
        "digitaldetox",
        "mentalhealth",
        "motionsickness",
        "selfcare"
    ],

    "Fitness & Workout": [
        "fitness",
        "workout",
        "gym",
        "exercise",
        "bodybuilding",
        "weightlifting"
    ],

    "Family & Parenting": [
        "babyshower",
        "motherhood",
        "motherslove",
        "momlife",
        "parenting",
        "family",
        "familylove",
        "familyvibes"
    ],

    "Brand Collaborations": [
        "sponsored",
        "collab",
        "advertisement",
        "temu",
        "temufinds",
        "temucreator",
        "flipkart",
        "meesho"
    ],

    "Technology & AI": [
        "chatgpt",
        "artificialintelligence",
        "technology",
        "tech",
        "software",
        "gadget"
    ],

    "Food & Cooking": [
        "food",
        "recipe",
        "cooking",
        "restaurant",
        "foodie",
        "cuisine"
    ],

    "Sustainability & Environment": [
        "sustainability",
        "sustainable",
        "environment",
        "climate",
        "ecofriendly",
        "nature"
    ],

    "Spirituality & Religion": [
        "spiritual",
        "religion",
        "temple",
        "puja",
        "pooja",
        "devotional",
        "yoga"
    ],

    "Dance & Performance": [
        "dance",
        "dancer",
        "choreography"
    ],

    "Podcast & Interviews": [
        "podcast",
        "interview"
    ]
}


# ==================================================
# CATEGORY FALLBACK
# ==================================================

CATEGORY_MAP = {

    "education":
        "Education & Facts",

    "technology":
        "Technology & AI",

    "entertainment":
        "Comedy & Entertainment",

    "fashion":
        "Fashion & Style",

    "lifestyle":
        "Travel & Lifestyle",

    "beauty":
        "Beauty & Grooming",

    "makeup":
        "Beauty & Grooming",

    "henna":
        "Beauty & Grooming",

    "fitness":
        "Fitness & Workout",

    "health":
        "Health & Wellness",

    "sustainability":
        "Sustainability & Environment",

    "family":
        "Family & Parenting",

    "dance":
        "Dance & Performance",

    "food":
        "Food & Cooking"
}


# ==================================================
# CATEGORY SUPPORT
#
# Used to decide whether a weaker secondary
# hashtag theme should still be retained.
# ==================================================

CATEGORY_THEME_SUPPORT = {

    "education": {
        "Education & Facts"
    },

    "technology": {
        "Technology & AI"
    },

    "entertainment": {
        "Comedy & Entertainment"
    },

    "fashion": {
        "Fashion & Style"
    },

    "lifestyle": {
        "Travel & Lifestyle"
    },

    "beauty": {
        "Beauty & Grooming"
    },

    "makeup": {
        "Beauty & Grooming"
    },

    "henna": {
        "Beauty & Grooming"
    },

    "fitness": {
        "Fitness & Workout"
    },

    "health": {
        "Health & Wellness"
    },

    "sustainability": {
        "Sustainability & Environment"
    },

    "family": {
        "Family & Parenting"
    },

    "dance": {
        "Dance & Performance"
    },

    "food": {
        "Food & Cooking"
    }
}


# ==================================================
# HELPERS
# ==================================================

def parse_cleaned_hashtags(value):

    if pd.isna(value):
        return []

    tags = []

    for part in str(value).split(";"):

        tag = (
            part
            .strip()
            .lower()
            .lstrip("#")
        )

        if tag:
            tags.append(
                tag
            )

    return tags


def keyword_matches_tag(
    keyword,
    tag
):

    keyword = keyword.lower()
    tag = tag.lower()


    # Exact match
    if tag == keyword:
        return True


    # Supports compound hashtags such as:
    #
    # stockmarketindia
    # mathteacher
    # festivefashion
    # babyshowerdecor
    #
    if keyword in tag:
        return True


    return False


def category_fallback(
    category
):

    if pd.isna(category):
        return "Other"


    category_text = str(
        category
    ).strip()


    category_lower = (
        category_text.lower()
    )


    themes = []


    for keyword, theme in CATEGORY_MAP.items():

        if keyword in category_lower:

            if theme not in themes:

                themes.append(
                    theme
                )


    if themes:

        return ", ".join(
            themes[:3]
        )


    if category_text:
        return category_text


    return "Other"


def category_supported_themes(
    category
):

    if pd.isna(category):
        return set()


    category = str(
        category
    ).lower()


    supported = set()


    for keyword, themes in CATEGORY_THEME_SUPPORT.items():

        if keyword in category:

            supported.update(
                themes
            )


    return supported


# ==================================================
# LOAD DATA
# ==================================================

queue = pd.read_csv(
    QUEUE_FILE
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


hashtags["username"] = (
    hashtags["username"]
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
print("CONTENT THEME DERIVATION")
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
# DERIVE THEMES
# ==================================================

results = []


for _, queue_row in successful.iterrows():

    username = queue_row[
        "username"
    ]

    category = queue_row.get(
        "category",
        ""
    )


    # ==================================================
    # GET CLEANED HASHTAGS
    # ==================================================

    hashtag_row = hashtags[
        hashtags["username"]
        == username
    ]


    if hashtag_row.empty:

        cleaned_tags = []

    else:

        cleaned_tags = parse_cleaned_hashtags(
            hashtag_row[
                "cleaned_hashtags"
            ].iloc[0]
        )


    # ==================================================
    # SCORE THEMES
    # ==================================================

    theme_scores = defaultdict(
        int
    )

    matched_tags = defaultdict(
        list
    )


    for tag in cleaned_tags:

        for theme, keywords in THEME_KEYWORDS.items():

            for keyword in keywords:

                if keyword_matches_tag(
                    keyword,
                    tag
                ):

                    theme_scores[
                        theme
                    ] += 1


                    if tag not in matched_tags[
                        theme
                    ]:

                        matched_tags[
                            theme
                        ].append(
                            tag
                        )


                    # One hashtag counts only once
                    # for the same theme.
                    break


    # ==================================================
    # SORT THEMES
    # ==================================================

    ranked_themes = sorted(

        theme_scores.items(),

        key=lambda item: (
            -item[1],
            item[0]
        )
    )


    # ==================================================
    # CATEGORY SUPPORT
    # ==================================================

    supported_by_category = category_supported_themes(
        category
    )


    # ==================================================
    # CONFIDENCE FILTER
    #
    # Primary:
    # keep strongest hashtag theme.
    #
    # Secondary:
    # keep only if:
    #
    # 1. >= 2 distinct hashtag matches
    #
    # OR
    #
    # 2. discovery category supports that theme
    # ==================================================

    detected_themes = []


    for theme, score in ranked_themes:

        if score <= 0:
            continue


        # First / strongest theme must have enough evidence
        if not detected_themes:

            if (
                score >= 2
                or
                theme in supported_by_category
            ):

                detected_themes.append(
                    theme
                )


        # Secondary themes require stronger evidence
        elif (
            score >= 2
            or
            theme in supported_by_category
        ):

            detected_themes.append(
                theme
            )


        # Maximum 3 themes
        if len(
            detected_themes
        ) >= 3:

            break


    # ==================================================
    # HASHTAG RESULT OR CATEGORY FALLBACK
    # ==================================================

    if detected_themes:

        content_themes = ", ".join(
            detected_themes
        )


        source = (
            "Hashtag Analysis"
        )


        score_text = "; ".join(

            f"{theme}={theme_scores[theme]}"

            for theme in detected_themes
        )


        evidence_text = "; ".join(

            (
                f"{theme}: "
                +
                ", ".join(
                    "#" + tag

                    for tag in matched_tags[
                        theme
                    ][:5]
                )
            )

            for theme in detected_themes
        )


    else:

        content_themes = category_fallback(
            category
        )


        source = (
            "Category Fallback"
        )


        score_text = (
            "No meaningful hashtag match"
        )


        evidence_text = (
            "Category: "
            + str(category)
        )


    # ==================================================
    # SAVE THIS ACCOUNT'S RESULT
    #
    # IMPORTANT:
    # This is INSIDE the account loop.
    # ==================================================

    results.append({

        "username":
            username,

        "category":
            category,

        "content_themes":
            content_themes,

        "theme_scores":
            score_text,

        "theme_source":
            source,

        "theme_evidence":
            evidence_text
    })


# ==================================================
# CREATE OUTPUT DATAFRAME
# ==================================================

results_df = pd.DataFrame(
    results
)


# ==================================================
# SAVE
# ==================================================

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
            "category",
            "content_themes",
            "theme_scores",
            "theme_source"
        ]
    ].to_string(
        index=False
    )
)


# ==================================================
# THEME SOURCE COUNTS
# ==================================================

print("\nTheme source counts:")


print(
    results_df[
        "theme_source"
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
    "Missing themes:",
    results_df[
        "content_themes"
    ].isna().sum()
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