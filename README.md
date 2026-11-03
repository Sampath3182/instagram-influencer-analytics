# Instagram Influencer Analytics & Ranking System

An end-to-end data analytics and machine learning project covering **public influencer discovery, data collection, preprocessing, feature engineering, NLP classification, engagement prediction, behavioral pattern analysis, influencer ranking, and interactive visualization**.

The original project was developed using **2,024 unique public Instagram influencer/page profiles**, each with fewer than 1 million followers.

> This public GitHub version does not include the identifiable master dataset, contact information, browser sessions, credentials, cookies, or other private working files. A small anonymized analytical sample is included for demonstration.

---

## Project Overview

Follower count alone is not enough to evaluate an influencer.

This project builds a broader analytical framework using:

- Audience reach
- Observed engagement
- Posting frequency
- Hashtag behavior
- Content category
- Predicted engagement
- Behavioral pattern signals
- Composite ranking

The complete workflow was:

```text
Public Influencer Discovery
        |
        v
Candidate Validation
        |
        v
Public Profile Collection
        |
        v
Recent Engagement Collection
        |
        v
Hashtag Collection
        |
        v
Data Cleaning and Preprocessing
        |
        v
Master Dataset
        |
        v
Feature Engineering
        |
        +-----------------------------+
        |              |              |
        v              v              v
 Engagement        NLP Content     Automation
 Prediction        Classification  Pattern Analysis
        |              |              |
        +--------------+--------------+
                       |
                       v
              Influencer Ranking
                       |
                       v
             Interactive Dashboard
```

---

## Dataset

The final analytical dataset contained:

| Metric | Value |
|---|---:|
| Unique influencer/page profiles | 2,024 |
| Duplicate handles | 0 |
| Maximum follower count | 997,000 |
| Median follower count | 42,000 |
| Median engagement rate | 5.44% |
| Mean engagement rate | 24.69% |
| Average estimated posts per month | 10.32 |
| Profiles with publicly listed contact information | 480 |

The difference between mean and median engagement shows that engagement was strongly right-skewed.

The original identifiable master dataset is intentionally not included in this public repository.

The repository contains:

```text
data/sample_influencer_analytics.csv
```

This file contains a **200-row anonymized analytical sample**.

Real account identifiers were replaced with anonymous IDs such as:

```text
INF_0001
INF_0002
INF_0003
```

The public sample excludes:

- Instagram handles
- Names/usernames
- Email addresses
- Bios
- Profile URLs
- Account-specific notes

---

## Repository Structure

```text
instagram-influencer-analytics/
|
|-- README.md
|-- requirements.txt
|-- .gitignore
|
|-- data/
|   `-- sample_influencer_analytics.csv
|
|-- dashboard/
|   `-- dashboard_preview.html
|
`-- src/
    |
    |-- collection/
    |   |-- append_candidates.py
    |   |-- collect_profiles.py
    |   |-- collect_engagement.py
    |   `-- collect_hashtags.py
    |
    |-- preprocessing/
    |   |-- build_batch_master.py
    |   |-- calculate_posting_frequency.py
    |   |-- clean_hashtags.py
    |   |-- derive_automation_signals.py
    |   |-- derive_content_themes.py
    |   `-- merge_batch_into_master.py
    |
    `-- analysis/
        |-- feature_engineering.py
        |-- engagement_oof_predictions.py
        |-- nlp_content_classifier.py
        |-- automation_propensity.py
        |-- rank_influencers.py
        `-- build_public_dashboard.py
```

---

# 1. Public Data Collection

The first stage of the project focused on building the dataset instead of starting with an already prepared CSV.

Candidate influencer/page accounts were discovered and then validated against the project eligibility criteria.

The collection pipeline gathered public profile and recent-post information required for downstream analysis.

Relevant scripts:

```text
src/collection/append_candidates.py
src/collection/collect_profiles.py
src/collection/collect_engagement.py
src/collection/collect_hashtags.py
```

Selenium was used for browser-based collection.

The collection workflow was designed around normal public access and did not intentionally bypass CAPTCHA systems, authentication restrictions, access controls, or platform rate limits.

Credentials, cookies, browser sessions, and local browser profiles are not included in this repository.

---

# 2. Data Cleaning and Preprocessing

Raw collection output required multiple preprocessing stages before it could be used for analysis.

The preprocessing pipeline handled:

- Hashtag cleaning
- Posting-frequency estimation
- Content-theme derivation
- Behavioral indicators
- Batch validation
- Dataset merging
- Master dataset construction

Relevant scripts are stored under:

```text
src/preprocessing/
```

The final dataset passed validation with:

```text
Rows:                 2,024
Unique handles:       2,024
Duplicate handles:    0
Accounts >= 1M:       0
Missing engagement:   0
Missing posting freq: 0
Missing themes:       0
```

---

# 3. Feature Engineering

The cleaned dataset was transformed into model-ready analytical features.

Important engineered variables included:

- Log-transformed follower count
- Log-transformed following count
- Log-transformed total posts
- Log-transformed posting frequency
- Follower-to-following ratio
- Hashtag count
- Hashtag repetition index
- Theme count
- Text-length features
- Engagement transformation
- Behavioral indicators

Log transformations were used because several numerical variables were strongly skewed.

Implementation:

```text
src/analysis/feature_engineering.py
```

---

# 4. Engagement Prediction

A regression model was developed to test how well profile-level characteristics could predict engagement.

The target was transformed using:

```text
log1p(Engagement_Rate_Percent)
```

Average likes and average comments were deliberately excluded from the predictors because they directly contribute to engagement-rate calculation and would create target leakage.

A **5-fold out-of-fold evaluation** was used.

Each profile's final prediction was generated by a model that had not been trained using that profile.

## Engagement Model Results

| Metric | Result |
|---|---:|
| OOF Log R2 | 0.0356 |
| Raw MAE | 24.41 percentage points |
| Raw Median Absolute Error | 4.76 percentage points |
| Baseline Log R2 | -0.0238 |

The model demonstrated limited predictive strength.

Instead of overstating the result, predicted engagement was assigned only a small weight in the final ranking system.

Implementation:

```text
src/analysis/engagement_oof_predictions.py
```

---

# 5. NLP Content Classification

Natural Language Processing was used to classify influencer content categories.

Complete post captions were not retained in the source dataset, so the NLP experiment used the text that was actually available:

```text
Instagram Bio + Cleaned Hashtags
```

The public GitHub version does not include the original bio text.

A custom **Multinomial Naive Bayes classifier** was implemented using NumPy and Pandas.

Evaluation used stratified 5-fold out-of-fold validation.

## NLP Results

| Metric | Result |
|---|---:|
| OOF Accuracy | 51.28% |
| Macro F1 | 0.3867 |
| Majority-Class Baseline | 21.44% |

The model substantially exceeded the majority-class baseline.

Performance was stronger for larger categories such as:

- Fitness
- Food and Cooking
- Beauty and Skincare

Smaller classes were more difficult to classify because of class imbalance and limited training examples.

Implementation:

```text
src/analysis/nlp_content_classifier.py
```

---

# 6. Automation Pattern Analysis

Actual use of automation software cannot be reliably proven from public profile information.

For this reason, the project does **not** label accounts as confirmed automation users.

Instead, an **Automation Propensity Score** was created from observable behavioral patterns.

The score combines:

```text
45% Hashtag Repetition Percentile
35% Posting Frequency Percentile
20% Hashtag Count Percentile
```

The resulting bands are:

```text
Low
Moderate
Elevated
High Pattern Propensity
```

The full dataset contained **146 profiles in the High Pattern Propensity band**.

This score is an analytical signal only and does not prove that an account uses automation software.

Implementation:

```text
src/analysis/automation_propensity.py
```

---

# 7. Influencer Ranking

The final system ranks influencers using multiple signals rather than simply sorting by follower count.

The ranking formula is:

```text
Influencer Score =

50% Observed Engagement Percentile
+ 10% OOF Predicted Engagement Percentile
+ 20% Reach Percentile
+ 10% Posting Consistency Percentile
+ 10% Hashtag Diversity Percentile
```

Percentile-based scoring was used to reduce the impact of extreme raw values.

Observed engagement receives the largest weight because it represents actual measured behavior.

Predicted engagement receives only 10% because the predictive model demonstrated limited out-of-fold performance.

Implementation:

```text
src/analysis/rank_influencers.py
```

---

# 8. Interactive Dashboard

A standalone interactive dashboard was built using Plotly.

The original project dashboard included:

- Project KPIs
- Top-ranked influencers
- Category distribution
- Followers vs engagement
- Automation propensity distribution
- NLP class-level performance
- Observed vs predicted engagement
- Ranked influencer table

The completed project dashboard summarized:

| Dashboard KPI | Value |
|---|---:|
| Profiles analyzed | 2,024 |
| Median engagement | 5.44% |
| Public contact availability | 480 |
| High pattern propensity | 146 |
| NLP OOF accuracy | 51.28% |

For the public GitHub repository, a separate anonymized dashboard preview is included:

```text
dashboard/dashboard_preview.html
```

The public dashboard uses only the anonymized sample dataset.

Dashboard generation:

```text
src/analysis/build_public_dashboard.py
```

---

# Key Findings

## Engagement was highly skewed

The full dataset had:

```text
Median engagement: 5.44%
Mean engagement:   24.69%
```

The large difference between mean and median shows that extreme engagement observations had a strong effect on raw averages.

---

## Followers alone were not sufficient

Higher follower counts did not consistently correspond to stronger relative engagement.

Smaller and mid-sized profiles could outperform larger accounts on engagement rate.

---

## Profile-level engagement prediction was difficult

The engagement model demonstrated weak out-of-fold predictive performance.

This suggests that several important drivers of engagement were not represented by profile-level variables alone.

Possible additional factors include:

- Content quality
- Video format
- Posting time
- Audience characteristics
- Trends
- Collaborations
- Recommendation-system effects

---

## Text contained meaningful niche information

Using only bios and cleaned hashtags, the NLP model achieved:

```text
51.28% OOF Accuracy
```

compared with a:

```text
21.44% Majority-Class Baseline
```

This shows that profile-level text contains meaningful information about influencer content categories.

---

## Behavioral signals should not be treated as proof

Automation-related analysis was deliberately presented as pattern propensity rather than confirmed automation usage.

This distinction was maintained throughout the analysis and reporting.

---

# Technologies Used

| Area | Technology |
|---|---|
| Programming | Python |
| Data manipulation | Pandas |
| Numerical computing | NumPy |
| Visualization | Plotly |
| Browser-based collection | Selenium |
| NLP | Multinomial Naive Bayes |
| Regression | NumPy linear regression |
| Evaluation | 5-fold out-of-fold validation |
| Storage | CSV / Excel |
| Dashboard | Plotly HTML |

The final analytical pipeline does not depend on scikit-learn.

---

# Installation

Clone the repository and install the required packages:

```bash
pip install -r requirements.txt
```

The project uses:

```text
pandas
numpy
plotly
selenium
```

Collection scripts may require local browser configuration and suitable public input sources before execution.

---

# Public Sample Dataset

The included sample dataset is:

```text
data/sample_influencer_analytics.csv
```

It contains 200 anonymized records with analytical features such as:

- Followers
- Following
- Total posts
- Category
- Engagement rate
- Posting frequency
- Hashtag count
- Hashtag repetition
- Content themes
- Follower-to-following ratio
- Predicted engagement
- Automation propensity
- Influencer score

The sample is intended to demonstrate the analytical structure of the project without publishing direct identifiers.

---

# Responsible Data Use

The public portfolio version was intentionally separated from the original internship working directory.

It does not publish:

- The identifiable master dataset
- Contact email addresses
- Instagram handles
- Names/usernames
- Bios
- Profile URLs
- Cookies
- Browser sessions
- Credentials
- Private working files

Collection code is included to demonstrate the engineering workflow and should only be used in accordance with applicable platform rules, access controls, and data-use requirements.

---

# Limitations

This project has several important limitations:

- Complete post captions were not available for the NLP experiment.
- NLP therefore used bios and cleaned hashtags.
- Engagement prediction demonstrated weak predictive strength.
- Content categories were imbalanced.
- Smaller categories had weaker NLP performance.
- Public behavioral patterns cannot confirm actual automation-tool usage.
- Engagement rates may contain extreme observations.
- The public dataset is an anonymized sample rather than the original identifiable research dataset.

These limitations are explicitly reported rather than hidden.

---

# Future Improvements

Possible future extensions include:

- Caption-level NLP
- Transformer-based text classification
- Image and video content features
- Time-series engagement modeling
- Audience-quality signals
- Brand-to-creator matching
- Campaign-specific recommendation systems
- Explainable ranking components
- Improved model calibration
- Multi-platform creator analytics

---

# Project Outcome

This project demonstrates an end-to-end data science workflow where the dataset itself was built as part of the project:

```text
Discovery
-> Collection
-> Validation
-> Cleaning
-> Feature Engineering
-> Machine Learning
-> NLP
-> Behavioral Analysis
-> Ranking
-> Visualization
```

The final workflow was successfully applied to **2,024 unique public influencer/page profiles**.

A key focus of the project was not only producing models and rankings, but also evaluating their limitations responsibly and preventing weak predictive results from dominating downstream decisions.