import pandas as pd
import numpy as np
import re
from collections import Counter
from pathlib import Path

INPUT = "phase2/phase2_features.csv"
OUTDIR = Path("phase2")
OUTDIR.mkdir(exist_ok=True)

df = pd.read_csv(INPUT)

# ==================================================
# TEXT PREPARATION
# Bio + cleaned hashtags only
# ==================================================

def clean_value(x):
    if pd.isna(x):
        return ""
    x = str(x).strip()
    if x.lower() in {
        "nan",
        "none",
        "not available"
    }:
        return ""
    return x

df["NLP_Source_Text"] = (
    df["Bio"].apply(clean_value)
    + " "
    + df["Cleaned_Hashtags"].apply(clean_value)
).str.lower()

STOPWORDS = {
    "the","and","for","with","this","that","from","your",
    "you","are","our","all","official","page","instagram",
    "in","on","of","to","a","an","is","at","by","my",
    "we","be","it","or","as","i","me","us","link",
    "follow","dm","contact"
}

def tokenize(text):
    tokens = re.findall(
        r"[a-z0-9_]+",
        str(text).lower()
    )

    return [
        t for t in tokens
        if len(t) >= 2
        and t not in STOPWORDS
        and not t.isdigit()
    ]

df["Tokens"] = (
    df["NLP_Source_Text"]
    .apply(tokenize)
)

# ==================================================
# TARGET CLASSES
#
# Keep 8 largest niches.
# Smaller niches grouped into Other.
# ==================================================

top_categories = (
    df["Category_Niche"]
    .value_counts()
    .head(8)
    .index
    .tolist()
)

df["NLP_Target"] = np.where(
    df["Category_Niche"].isin(
        top_categories
    ),
    df["Category_Niche"],
    "Other"
)

classes = sorted(
    df["NLP_Target"]
    .unique()
)

print("TARGET CLASSES:")
for c in classes:
    print(
        c,
        int(
            (df["NLP_Target"] == c).sum()
        )
    )

# ==================================================
# STRATIFIED 5-FOLD SPLIT
# ==================================================

N_FOLDS = 5
rng = np.random.default_rng(42)

fold_assignments = np.zeros(
    len(df),
    dtype=int
)

for label in classes:

    label_idx = np.where(
        df["NLP_Target"]
        .to_numpy() == label
    )[0]

    rng.shuffle(
        label_idx
    )

    for pos, idx in enumerate(
        label_idx
    ):
        fold_assignments[idx] = (
            pos % N_FOLDS
        )

oof_predictions = np.empty(
    len(df),
    dtype=object
)

# ==================================================
# MULTINOMIAL NAIVE BAYES
# ==================================================

VOCAB_SIZE = 2500
ALPHA = 1.0

for fold in range(N_FOLDS):

    test_idx = np.where(
        fold_assignments == fold
    )[0]

    train_idx = np.where(
        fold_assignments != fold
    )[0]

    train = df.iloc[
        train_idx
    ]

    test = df.iloc[
        test_idx
    ]

    # Vocabulary from training fold only
    vocab_counter = Counter()

    for tokens in train["Tokens"]:
        vocab_counter.update(
            tokens
        )

    vocab = [
        word
        for word, count
        in vocab_counter.most_common(
            VOCAB_SIZE
        )
        if count >= 2
    ]

    vocab_index = {
        word: i
        for i, word
        in enumerate(vocab)
    }

    V = len(vocab)

    class_doc_counts = Counter(
        train["NLP_Target"]
    )

    class_token_totals = {
        c: 0
        for c in classes
    }

    token_counts = {
        c: np.zeros(
            V,
            dtype=float
        )
        for c in classes
    }

    for _, row in train.iterrows():

        label = row[
            "NLP_Target"
        ]

        for token in row[
            "Tokens"
        ]:

            j = vocab_index.get(
                token
            )

            if j is not None:
                token_counts[
                    label
                ][j] += 1

                class_token_totals[
                    label
                ] += 1

    total_docs = len(train)

    log_prior = {}

    log_likelihood = {}

    for c in classes:

        log_prior[c] = np.log(
            class_doc_counts[c]
            / total_docs
        )

        denominator = (
            class_token_totals[c]
            + ALPHA * V
        )

        log_likelihood[c] = np.log(
            (
                token_counts[c]
                + ALPHA
            )
            / denominator
        )

    # Predict held-out fold
    for idx in test_idx:

        token_vector = np.zeros(
            V,
            dtype=float
        )

        for token in df.at[
            idx,
            "Tokens"
        ]:

            j = vocab_index.get(
                token
            )

            if j is not None:
                token_vector[j] += 1

        scores = {}

        for c in classes:

            scores[c] = (
                log_prior[c]
                + np.dot(
                    token_vector,
                    log_likelihood[c]
                )
            )

        predicted = max(
            scores,
            key=scores.get
        )

        oof_predictions[
            idx
        ] = predicted

    print(
        f"Fold {fold + 1}: "
        f"train={len(train_idx)}, "
        f"test={len(test_idx)}, "
        f"vocab={V}"
    )

# ==================================================
# METRICS
# ==================================================

actual = (
    df["NLP_Target"]
    .to_numpy()
)

accuracy = np.mean(
    actual
    == oof_predictions
)

majority_class = (
    df["NLP_Target"]
    .value_counts()
    .idxmax()
)

baseline_accuracy = np.mean(
    actual
    == majority_class
)

def class_f1(label):

    actual_positive = (
        actual == label
    )

    pred_positive = (
        oof_predictions == label
    )

    tp = np.sum(
        actual_positive
        & pred_positive
    )

    fp = np.sum(
        ~actual_positive
        & pred_positive
    )

    fn = np.sum(
        actual_positive
        & ~pred_positive
    )

    precision = (
        tp / (tp + fp)
        if (tp + fp) > 0
        else 0
    )

    recall = (
        tp / (tp + fn)
        if (tp + fn) > 0
        else 0
    )

    if (
        precision + recall
        == 0
    ):
        return 0.0

    return (
        2
        * precision
        * recall
        / (
            precision
            + recall
        )
    )

f1_scores = {
    c: class_f1(c)
    for c in classes
}

macro_f1 = np.mean(
    list(
        f1_scores.values()
    )
)

# ==================================================
# OUTPUTS
# ==================================================

results = df[
    [
        "Instagram_Handle",
        "Category_Niche",
        "NLP_Source_Text"
    ]
].copy()

results[
    "NLP_Target_Class"
] = actual

results[
    "NLP_Predicted_Class"
] = oof_predictions

results[
    "Prediction_Correct"
] = (
    results[
        "NLP_Target_Class"
    ]
    == results[
        "NLP_Predicted_Class"
    ]
)

results[
    "OOF_Fold"
] = (
    fold_assignments
    + 1
)

results.to_csv(
    OUTDIR
    / "nlp_content_classification_oof.csv",
    index=False
)

confusion = pd.crosstab(
    pd.Series(
        actual,
        name="Actual"
    ),
    pd.Series(
        oof_predictions,
        name="Predicted"
    )
)

confusion.to_csv(
    OUTDIR
    / "nlp_confusion_matrix.csv"
)

metrics = pd.DataFrame([
    {
        "Model":
            "Multinomial Naive Bayes",
        "Evaluation":
            "5-Fold Out-of-Fold",
        "Accuracy":
            accuracy,
        "Macro_F1":
            macro_f1,
        "Majority_Baseline_Accuracy":
            baseline_accuracy,
        "Text_Source":
            "Instagram Bio + Cleaned Hashtags"
    }
])

metrics.to_csv(
    OUTDIR
    / "nlp_model_metrics.csv",
    index=False
)

# ==================================================
# SUMMARY
# ==================================================

print()
print("====================================")
print("NLP CONTENT CLASSIFICATION COMPLETE")
print("====================================")

print(
    "ROWS:",
    len(results)
)

print(
    "UNIQUE HANDLES:",
    results[
        "Instagram_Handle"
    ].nunique()
)

print(
    "OOF ACCURACY:",
    round(
        accuracy,
        4
    )
)

print(
    "MACRO F1:",
    round(
        macro_f1,
        4
    )
)

print(
    "MAJORITY BASELINE:",
    round(
        baseline_accuracy,
        4
    )
)

print()
print("CLASS F1:")

for c in classes:
    print(
        c,
        round(
            f1_scores[c],
            4
        )
    )

print()
print("CONFUSION MATRIX:")
print(
    confusion
)

print()
print("SAVED:")
print(
    OUTDIR
    / "nlp_content_classification_oof.csv"
)
print(
    OUTDIR
    / "nlp_confusion_matrix.csv"
)
print(
    OUTDIR
    / "nlp_model_metrics.csv"
)
