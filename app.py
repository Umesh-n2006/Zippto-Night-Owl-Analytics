
import streamlit as st
import pandas as pd
import plotly.express as px

from zippto_common import (
    apply_theme,
    load_data,
    sidebar_filters,
    kpi,
    style_chart,
    currency,
    calculate_metrics,
    PURPLE,
    CYAN,
    GREEN,
    ORANGE
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Zippto | Business Overview",
    page_icon="🌙",
    layout="wide"
)

apply_theme()


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("🌙 Zippto Night Owl")
st.caption(
    "Business Overview | Night-time delivery performance and economics"
)

st.divider()


# --------------------------------------------------
# LOAD DATA AND FILTERS
# --------------------------------------------------

df = load_data()
filtered = sidebar_filters(df)

selected_city = st.session_state.get(
    "zippto_selected_city",
    "Select a city"
)

if selected_city == "Select a city":
    st.markdown("## Welcome to Zippto Night Owl")
    st.info(
        "👈 Select a city from the sidebar to explore its business performance."
    )

    st.markdown(
        """
        ### What you can explore

        - Business performance and order trends
        - Gross Merchandise Value (GMV)
        - Contribution and average order value
        - Night versus day performance
        - Time-band contribution analysis
        """
    )
    st.stop()

if filtered.empty:
    st.warning(
        "No data matches your current filters. "
        "Please adjust the filters in the sidebar."
    )
    st.stop()


# --------------------------------------------------
# SELECTED CITY
# --------------------------------------------------

st.subheader(f"📍 {selected_city} Business Performance")

metrics = calculate_metrics(filtered)


# --------------------------------------------------
# KPI SECTION
# --------------------------------------------------

st.markdown("### Key Business Metrics")

c1, c2, c3 = st.columns(3)

with c1:
    kpi(
        "Filtered Orders",
        f"{metrics['orders']:,}"
    )

with c2:
    kpi(
        "Gross Merchandise Value",
        currency(metrics["gmv"])
    )

with c3:
    kpi(
        "Average Order Value",
        currency(metrics["aov"])
    )

c4, c5, c6 = st.columns(3)

with c4:
    kpi(
        "Total Contribution",
        currency(metrics["contribution"])
    )

with c5:
    kpi(
        "Contribution / Order",
        currency(metrics["contribution_per_order"])
    )

with c6:
    kpi(
        "On-Time Delivery",
        f"{metrics['on_time']:.1f}%"
    )


# --------------------------------------------------
# DAY VS NIGHT PERFORMANCE
# --------------------------------------------------

st.divider()
st.markdown("### 🌗 Day vs Night Performance")

period_data = (
    filtered.groupby("period", observed=False)
    .agg(
        orders=("gmv", "size"),
        gmv=("gmv", "sum"),
        contribution=("contribution", "sum")
    )
    .reset_index()
)

period_data["contribution_per_order"] = (
    period_data["contribution"]
    / period_data["orders"].replace(0, pd.NA)
)

left, right = st.columns(2)

with left:

    fig = px.bar(
        period_data,
        x="period",
        y="orders",
        color="period",
        color_discrete_map={
            "Day": CYAN,
            "Night": PURPLE
        },
        title="Orders: Day vs Night",
        text_auto=".2s"
    )

    fig.update_layout(showlegend=False)
    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )

with right:

    fig = px.bar(
        period_data,
        x="period",
        y="contribution",
        color="period",
        color_discrete_map={
            "Day": CYAN,
            "Night": PURPLE
        },
        title="Contribution: Day vs Night",
        text_auto=".2s"
    )

    fig.update_layout(showlegend=False)
    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )


# --------------------------------------------------
# WEEKLY BUSINESS TREND
# --------------------------------------------------

st.divider()
st.markdown("### 📈 Weekly Business Trend")

weekly = (
    filtered.groupby("week")
    .agg(
        gmv=("gmv", "sum"),
        contribution=("contribution", "sum"),
        orders=("gmv", "size")
    )
    .reset_index()
    .sort_values("week")
)

fig = px.line(
    weekly,
    x="week",
    y="gmv",
    markers=True,
    title="Weekly GMV Trend",
    labels={
        "week": "Week",
        "gmv": "GMV (₹)"
    }
)

fig.update_traces(
    line=dict(color=CYAN, width=3),
    marker=dict(size=8)
)

st.plotly_chart(
    style_chart(fig),
    use_container_width=True
)


# --------------------------------------------------
# TIME-BAND PERFORMANCE
# --------------------------------------------------

st.divider()
st.markdown("### ⏰ Time-Band Performance")

hourly = (
    filtered.groupby("hour_band", observed=False)
    .agg(
        orders=("gmv", "size"),
        gmv=("gmv", "sum"),
        contribution=("contribution", "sum")
    )
    .reset_index()
)

hourly["hour_band"] = pd.Categorical(
    hourly["hour_band"],
    categories=[
        band for band in [
            "00-04", "04-12", "12-18", "18-24"
        ] if band in hourly["hour_band"].astype(str).values
    ],
    ordered=True
)

hourly = hourly.sort_values("hour_band")

left, right = st.columns(2)

with left:

    fig = px.bar(
        hourly,
        x="hour_band",
        y="orders",
        color="hour_band",
        title="Orders by Time Band",
        text_auto=".2s"
    )

    fig.update_layout(showlegend=False)

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )

with right:

    fig = px.bar(
        hourly,
        x="hour_band",
        y="contribution",
        color="hour_band",
        title="Contribution by Time Band",
        text_auto=".2s"
    )

    fig.update_layout(showlegend=False)

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )


# --------------------------------------------------
# BUSINESS INSIGHTS
# --------------------------------------------------

st.divider()
st.markdown("### 💡 Business Insights")

night_data = filtered[
    filtered["period"] == "Night"
]

day_data = filtered[
    filtered["period"] == "Day"
]

night_orders = len(night_data)
day_orders = len(day_data)

night_contribution_per_order = (
    night_data["contribution"].sum() / night_orders
    if night_orders else 0
)

day_contribution_per_order = (
    day_data["contribution"].sum() / day_orders
    if day_orders else 0
)

night_share = (
    night_orders / len(filtered) * 100
    if len(filtered) else 0
)

insight1, insight2 = st.columns(2)

with insight1:

    st.markdown("#### 🌙 Night Performance")

    st.metric(
        "Night Order Share",
        f"{night_share:.1f}%"
    )

    st.metric(
        "Night Contribution / Order",
        currency(night_contribution_per_order)
    )

with insight2:

    st.markdown("#### ☀️ Day Performance")

    st.metric(
        "Day Orders",
        f"{day_orders:,}"
    )

    st.metric(
        "Day Contribution / Order",
        currency(day_contribution_per_order)
    )

if night_orders == 0:
    st.info(
        "No night orders are available under the current filters."
    )
elif night_contribution_per_order < 0:
    st.warning(
        "Night-time contribution per order is negative. "
        "Review delivery costs, store costs and order economics."
    )
elif night_contribution_per_order < day_contribution_per_order:
    st.info(
        "Night-time contribution per order is positive but lower "
        "than daytime contribution. Review night operating costs."
    )
else:
    st.success(
        "Night-time contribution per order is at least as high "
        "as daytime contribution in the current selection."
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Zippto Night Owl | Business Overview | "
    "Results reflect the selected city and active filters."
)
