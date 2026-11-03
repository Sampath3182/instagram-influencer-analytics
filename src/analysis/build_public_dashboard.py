from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots


INPUT = Path("portfolio_version/data/sample_influencer_analytics.csv")
OUTPUT = Path("portfolio_version/dashboard/dashboard_preview.html")

df = pd.read_csv(INPUT)

# -------------------------------
# Basic checks
# -------------------------------

required = [
    "Influencer_ID",
    "Followers",
    "Category_Niche",
    "Engagement_Rate_Percent",
    "Automation_Propensity_Band",
    "Influencer_Score"
]

missing = [c for c in required if c not in df.columns]

if missing:
    raise ValueError(f"Missing required columns: {missing}")

# -------------------------------
# Summary values
# -------------------------------

total_profiles = len(df)
median_engagement = df["Engagement_Rate_Percent"].median()
median_followers = df["Followers"].median()

high_propensity = (
    df["Automation_Propensity_Band"]
    .astype(str)
    .str.contains("High", case=False, na=False)
    .sum()
)

# -------------------------------
# Dashboard layout
# -------------------------------

fig = make_subplots(
    rows=4,
    cols=2,
    specs=[
        [{"type": "indicator"}, {"type": "indicator"}],
        [{"type": "xy"}, {"type": "xy"}],
        [{"type": "xy"}, {"type": "xy"}],
        [{"type": "table", "colspan": 2}, None],
    ],
    subplot_titles=[
        "",
        "",
        "Top 15 Influencers by Composite Score",
        "Top Categories",
        "Followers vs Engagement",
        "Automation Propensity Distribution",
        "Top 20 Ranked Profiles",
    ],
    vertical_spacing=0.09,
)

# -------------------------------
# KPI cards
# -------------------------------

fig.add_trace(
    go.Indicator(
        mode="number",
        value=total_profiles,
        title={"text": "Anonymized Profiles"},
    ),
    row=1,
    col=1,
)

fig.add_trace(
    go.Indicator(
        mode="number",
        value=median_engagement,
        number={"suffix": "%", "valueformat": ".2f"},
        title={"text": "Median Engagement"},
    ),
    row=1,
    col=2,
)

# -------------------------------
# Top 15 ranking
# -------------------------------

top15 = (
    df.nlargest(15, "Influencer_Score")
    .sort_values("Influencer_Score")
)

fig.add_trace(
    go.Bar(
        x=top15["Influencer_Score"],
        y=top15["Influencer_ID"],
        orientation="h",
        name="Influencer Score",
        hovertemplate=(
            "ID: %{y}<br>"
            "Score: %{x:.2f}<extra></extra>"
        ),
    ),
    row=2,
    col=1,
)

# -------------------------------
# Category distribution
# -------------------------------

categories = (
    df["Category_Niche"]
    .value_counts()
    .head(12)
    .sort_values()
)

fig.add_trace(
    go.Bar(
        x=categories.values,
        y=categories.index,
        orientation="h",
        name="Category Count",
    ),
    row=2,
    col=2,
)

# -------------------------------
# Followers vs engagement
# -------------------------------

fig.add_trace(
    go.Scatter(
        x=df["Followers"],
        y=df["Engagement_Rate_Percent"],
        mode="markers",
        text=df["Influencer_ID"],
        customdata=df[["Category_Niche"]],
        name="Profiles",
        hovertemplate=(
            "ID: %{text}<br>"
            "Followers: %{x:,}<br>"
            "Engagement: %{y:.2f}%<br>"
            "Category: %{customdata[0]}"
            "<extra></extra>"
        ),
    ),
    row=3,
    col=1,
)

# Use log follower axis because follower counts are skewed
fig.update_xaxes(
    type="log",
    title_text="Followers (log scale)",
    row=3,
    col=1,
)

fig.update_yaxes(
    title_text="Engagement Rate (%)",
    row=3,
    col=1,
)

# -------------------------------
# Automation propensity
# -------------------------------

band_order = [
    "Low",
    "Moderate",
    "Elevated",
    "High Pattern Propensity",
]

band_counts = (
    df["Automation_Propensity_Band"]
    .value_counts()
    .reindex(band_order, fill_value=0)
)

fig.add_trace(
    go.Bar(
        x=band_counts.index,
        y=band_counts.values,
        name="Automation Propensity",
    ),
    row=3,
    col=2,
)

# -------------------------------
# Top 20 table
# -------------------------------

top20 = df.nlargest(20, "Influencer_Score").copy()

table_cols = [
    "Influencer_ID",
    "Category_Niche",
    "Followers",
    "Engagement_Rate_Percent",
    "Influencer_Score",
]

fig.add_trace(
    go.Table(
        header=dict(
            values=[
                "<b>Influencer ID</b>",
                "<b>Category</b>",
                "<b>Followers</b>",
                "<b>Engagement %</b>",
                "<b>Score</b>",
            ]
        ),
        cells=dict(
            values=[
                top20["Influencer_ID"],
                top20["Category_Niche"],
                top20["Followers"].map(
                    lambda x: f"{int(x):,}"
                ),
                top20["Engagement_Rate_Percent"].map(
                    lambda x: f"{x:.2f}"
                ),
                top20["Influencer_Score"].map(
                    lambda x: f"{x:.2f}"
                ),
            ]
        ),
    ),
    row=4,
    col=1,
)

# -------------------------------
# Layout
# -------------------------------

fig.update_layout(
    title={
        "text": (
            "Instagram Influencer Analytics"
            "<br><sup>"
            "Public portfolio preview using a 200-row anonymized sample"
            "</sup>"
        ),
        "x": 0.5,
    },
    height=1800,
    showlegend=False,
    margin=dict(l=80, r=80, t=120, b=80),
)

OUTPUT.parent.mkdir(
    parents=True,
    exist_ok=True
)

fig.write_html(
    OUTPUT,
    include_plotlyjs=True,
    full_html=True,
)

print("====================================")
print("PUBLIC DASHBOARD CREATED")
print("====================================")
print("ROWS:", total_profiles)
print("MEDIAN ENGAGEMENT:", round(median_engagement, 2))
print("MEDIAN FOLLOWERS:", round(median_followers, 0))
print("HIGH PROPENSITY:", high_propensity)
print("OUTPUT:", OUTPUT)
print("SIZE MB:", round(OUTPUT.stat().st_size / 1024 / 1024, 2))
