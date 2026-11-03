import pandas as pd
import numpy as np
from pathlib import Path

INPUT = "phase2/phase2_features.csv"
OUTPUT = Path("phase2/engagement_predictions_oof.csv")

df = pd.read_csv(INPUT)

numeric_features = [
    "Followers_Log",
    "Following_Log",
    "Total_Posts_Log",
    "Posting_Frequency_Log",
    "Has_Public_Email",
    "Hashtag_Count",
    "Hashtag_Repetition_Index",
    "Theme_Count",
    "Bio_Length",
    "Bio_Word_Count",
    "Follower_Following_Ratio",
]

categorical_features = [
    "Category_Niche",
    "Content_Themes",
    "Theme_Source",
]

target = "Engagement_Log"

N_FOLDS = 5
rng = np.random.default_rng(42)

indices = np.arange(len(df))
rng.shuffle(indices)

folds = np.array_split(
    indices,
    N_FOLDS
)

oof_log_pred = np.full(
    len(df),
    np.nan
)

baseline_log_pred = np.full(
    len(df),
    np.nan
)

fold_number = np.zeros(
    len(df),
    dtype=int
)

for fold_i, test_idx in enumerate(
    folds,
    start=1
):
    train_idx = np.setdiff1d(
        indices,
        test_idx
    )

    train = df.iloc[
        train_idx
    ].copy()

    test = df.iloc[
        test_idx
    ].copy()

    # ==============================
    # Numeric preprocessing
    # Train statistics only
    # ==============================

    train_num = (
        train[numeric_features]
        .apply(
            pd.to_numeric,
            errors="coerce"
        )
    )

    test_num = (
        test[numeric_features]
        .apply(
            pd.to_numeric,
            errors="coerce"
        )
    )

    medians = train_num.median()

    train_num = train_num.fillna(
        medians
    )

    test_num = test_num.fillna(
        medians
    )

    means = train_num.mean()

    stds = (
        train_num.std()
        .replace(0, 1)
    )

    train_num = (
        train_num - means
    ) / stds

    test_num = (
        test_num - means
    ) / stds

    # ==============================
    # Categorical encoding
    # ==============================

    train_cat = pd.get_dummies(
        train[
            categorical_features
        ].fillna("Unknown"),
        dtype=float
    )

    test_cat = pd.get_dummies(
        test[
            categorical_features
        ].fillna("Unknown"),
        dtype=float
    )

    test_cat = test_cat.reindex(
        columns=train_cat.columns,
        fill_value=0
    )

    # ==============================
    # Design matrices
    # ==============================

    X_train = pd.concat(
        [
            train_num.reset_index(
                drop=True
            ),
            train_cat.reset_index(
                drop=True
            )
        ],
        axis=1
    ).to_numpy(
        dtype=float
    )

    X_test = pd.concat(
        [
            test_num.reset_index(
                drop=True
            ),
            test_cat.reset_index(
                drop=True
            )
        ],
        axis=1
    ).to_numpy(
        dtype=float
    )

    X_train = np.column_stack(
        [
            np.ones(len(X_train)),
            X_train
        ]
    )

    X_test = np.column_stack(
        [
            np.ones(len(X_test)),
            X_test
        ]
    )

    y_train = train[
        target
    ].to_numpy(
        dtype=float
    )

    coef, _, _, _ = np.linalg.lstsq(
        X_train,
        y_train,
        rcond=None
    )

    fold_pred = (
        X_test @ coef
    )

    oof_log_pred[
        test_idx
    ] = fold_pred

    baseline_log_pred[
        test_idx
    ] = np.median(
        y_train
    )

    fold_number[
        test_idx
    ] = fold_i

    print(
        f"Fold {fold_i}: "
        f"train={len(train_idx)}, "
        f"test={len(test_idx)}"
    )

# ==================================
# Convert back to engagement %
# ==================================

actual_log = df[
    target
].to_numpy(
    dtype=float
)

actual_raw = np.expm1(
    actual_log
)

oof_raw = np.maximum(
    np.expm1(
        oof_log_pred
    ),
    0
)

baseline_raw = np.maximum(
    np.expm1(
        baseline_log_pred
    ),
    0
)

# ==================================
# Metrics
# ==================================

def r2(actual, predicted):
    ss_res = np.sum(
        (actual - predicted) ** 2
    )

    ss_tot = np.sum(
        (
            actual
            - np.mean(actual)
        ) ** 2
    )

    return float(
        1 - ss_res / ss_tot
    )

def mae(actual, predicted):
    return float(
        np.mean(
            np.abs(
                actual - predicted
            )
        )
    )

def medae(actual, predicted):
    return float(
        np.median(
            np.abs(
                actual - predicted
            )
        )
    )

print()
print("====================================")
print("5-FOLD OOF ENGAGEMENT MODEL")
print("====================================")

print(
    "OOF LOG R2:",
    round(
        r2(
            actual_log,
            oof_log_pred
        ),
        6
    )
)

print(
    "OOF RAW MAE:",
    round(
        mae(
            actual_raw,
            oof_raw
        ),
        4
    )
)

print(
    "OOF RAW MEDIAN AE:",
    round(
        medae(
            actual_raw,
            oof_raw
        ),
        4
    )
)

print()
print(
    "BASELINE LOG R2:",
    round(
        r2(
            actual_log,
            baseline_log_pred
        ),
        6
    )
)

print(
    "BASELINE RAW MAE:",
    round(
        mae(
            actual_raw,
            baseline_raw
        ),
        4
    )
)

print(
    "BASELINE RAW MEDIAN AE:",
    round(
        medae(
            actual_raw,
            baseline_raw
        ),
        4
    )
)

# ==================================
# Save
# ==================================

out = df[
    [
        "Instagram_Handle",
        "Category_Niche",
        "Followers",
        "Engagement_Rate_Percent"
    ]
].copy()

out[
    "Predicted_Engagement_Percent"
] = oof_raw

out[
    "OOF_Fold"
] = fold_number

out.to_csv(
    OUTPUT,
    index=False
)

print()
print("ROWS:", len(out))
print(
    "MISSING PREDICTIONS:",
    out[
        "Predicted_Engagement_Percent"
    ].isna().sum()
)

print(
    "UNIQUE HANDLES:",
    out[
        "Instagram_Handle"
    ].nunique()
)

print()
print(
    "SAVED:",
    OUTPUT
)
