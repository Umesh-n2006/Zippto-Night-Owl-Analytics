
from pathlib import Path
import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# --------------------------------------------------
# FILE PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "dashboard_data.csv.gz"
EXPERIMENT_FILE = BASE_DIR / "experiment_summary.json"


# --------------------------------------------------
# THEME COLORS
# --------------------------------------------------

BG = "#080D20"
PURPLE = "#9B6DFF"
CYAN = "#20D9E8"
GREEN = "#20D6A0"
RED = "#FF6488"
ORANGE = "#FFAE57"

HOUR_ORDER = ["00-04", "04-12", "12-18", "18-24"]


# --------------------------------------------------
# PAGE THEME
# --------------------------------------------------

def apply_theme():
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #080D20;
            color: #F3F4F8;
        }

        section[data-testid="stSidebar"] {
            background-color: #10172B;
        }

        h1, h2, h3 {
            color: #F3F4F8;
        }

        div[data-testid="stMetric"] {
            background: linear-gradient(
                135deg,
                rgba(155,109,255,0.12),
                rgba(32,217,232,0.06)
            );
            border: 1px solid rgba(155,109,255,0.22);
            padding: 12px 14px;
            border-radius: 12px;
            min-height: 85px;
        }

        div[data-testid="stMetricLabel"] p {
            font-size: 12px !important;
            color: #AEB8D0 !important;
        }

        div[data-testid="stMetricValue"] {
            font-size: 22px !important;
            color: #FFFFFF !important;
        }

        div[data-testid="stMetricValue"] > div {
            font-size: 22px !important;
        }

        div[data-testid="stMetricDelta"] {
            font-size: 11px !important;
        }

        div[data-testid="stAlert"] {
            border-radius: 10px;
        }

        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
        }

        </style>
        """,
        unsafe_allow_html=True
    )


# --------------------------------------------------
# LOAD DASHBOARD DATA
# --------------------------------------------------

@st.cache_data
def load_data():
    if not DATA_FILE.exists():
        st.error(f"Dataset not found: {DATA_FILE.name}")
        st.stop()

    df = pd.read_csv(DATA_FILE)

    required_columns = [
        "date", "hour", "week", "city",
        "gmv", "margin", "store_cost",
        "on_time", "refund", "g"
    ]

    missing_columns = [
        col for col in required_columns if col not in df.columns
    ]

    if missing_columns:
        st.error(
            "The dataset is missing required columns: "
            + ", ".join(missing_columns)
        )
        st.stop()

    # Convert numeric columns
    numeric_columns = [
        "hour", "week", "gmv", "margin",
        "store_cost", "on_time", "refund"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Convert date
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # Remove rows missing essential values
    df = df.dropna(
        subset=["date", "hour", "week", "city"]
    ).copy()

    df["city"] = df["city"].astype(str).str.strip()
    df["g"] = df["g"].fillna("Unknown").astype(str)

    # Create time bands
    df["hour_band"] = pd.cut(
        df["hour"],
        bins=[-1, 3, 11, 17, 23],
        labels=HOUR_ORDER,
        include_lowest=True
    )

    df["hour_band"] = df["hour_band"].astype(str)

    # Create Night / Day classification
    df["period"] = df["hour"].apply(
        lambda x: "Night" if 0 <= x <= 3 else "Day"
    )

    # Contribution calculation
    df["contribution"] = (
        df["margin"].fillna(0)
        - df["store_cost"].fillna(0)
    )

    return df


# --------------------------------------------------
# LOAD EXPERIMENT SUMMARY
# --------------------------------------------------

@st.cache_data
def load_experiment():
    if not EXPERIMENT_FILE.exists():
        return {}

    try:
        with open(EXPERIMENT_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return {}


# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

def sidebar_filters(df):

    st.sidebar.title("🎛️ Dashboard Filters")
    st.sidebar.caption("Choose your analysis settings")

    cities = sorted(df["city"].dropna().unique().tolist())

    selected_city = st.sidebar.selectbox(
        "Select City",
        options=["Select a city"] + cities,
        index=0,
        key="zippto_city"
    )

    st.session_state["zippto_selected_city"] = selected_city

    selected_hours = st.sidebar.multiselect(
        "Time Band",
        options=HOUR_ORDER,
        default=[],
        key="zippto_hours"
    )

    groups = sorted(df["g"].dropna().unique().tolist())

    selected_groups = st.sidebar.multiselect(
        "Experiment Group",
        options=groups,
        default=[],
        key="zippto_groups"
    )

    min_week = int(df["week"].min())
    max_week = int(df["week"].max())

    if min_week == max_week:
        selected_weeks = (min_week, max_week)
        st.sidebar.caption(f"Week: {min_week}")
    else:
        selected_weeks = st.sidebar.slider(
            "Week Range",
            min_value=min_week,
            max_value=max_week,
            value=(min_week, max_week),
            key="zippto_weeks"
        )

    night_only = st.sidebar.toggle(
        "Night Orders Only",
        value=False,
        key="zippto_night_only"
    )

    st.sidebar.divider()
    st.sidebar.caption("Zippto Night Owl Analytics")

    # Do not show combined-city data initially
    if selected_city == "Select a city":
        return pd.DataFrame()

    filtered = df[df["city"] == selected_city].copy()

    if selected_hours:
        filtered = filtered[
            filtered["hour_band"].isin(selected_hours)
        ]

    if selected_groups:
        filtered = filtered[
            filtered["g"].isin(selected_groups)
        ]

    filtered = filtered[
        filtered["week"].between(
            selected_weeks[0],
            selected_weeks[1]
        )
    ]

    if night_only:
        filtered = filtered[filtered["period"] == "Night"]

    return filtered


# --------------------------------------------------
# KPI CARD
# --------------------------------------------------

def kpi(label, value, delta=None):
    st.metric(
        label=label,
        value=value,
        delta=delta
    )


# --------------------------------------------------
# CHART STYLING
# --------------------------------------------------

def style_chart(fig, height=350):

    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            color="#E8ECF7",
            family="Arial"
        ),
        margin=dict(l=20, r=20, t=45, b=20),
        legend=dict(
            bgcolor="rgba(0,0,0,0)"
        ),
        title_font=dict(
            size=17,
            color="#FFFFFF"
        ),
        xaxis=dict(
            showgrid=False,
            zeroline=False
        ),
        yaxis=dict(
            gridcolor="rgba(255,255,255,0.08)",
            zeroline=False
        )
    )

    return fig


# --------------------------------------------------
# FORMATTING FUNCTIONS
# --------------------------------------------------

def currency(value):
    return f"₹{value:,.2f}"


def calculate_metrics(df):

    if df.empty:
        return {
            "orders": 0,
            "gmv": 0,
            "aov": 0,
            "contribution": 0,
            "contribution_per_order": 0,
            "on_time": 0
        }

    orders = len(df)
    gmv = df["gmv"].sum()
    contribution = df["contribution"].sum()

    aov = gmv / orders if orders else 0

    contribution_per_order = (
        contribution / orders if orders else 0
    )

    on_time = df["on_time"].mean()

    if pd.notna(on_time) and on_time <= 1:
        on_time = on_time * 100

    return {
        "orders": orders,
        "gmv": gmv,
        "aov": aov,
        "contribution": contribution,
        "contribution_per_order": contribution_per_order,
        "on_time": on_time if pd.notna(on_time) else 0
    }
