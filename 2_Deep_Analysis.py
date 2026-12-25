
import streamlit as st
import pandas as pd
import plotly.express as px

from zippto_common import (
    apply_theme,
    load_data,
    load_experiment,
    sidebar_filters,
    style_chart,
    currency,
    calculate_metrics,
    PURPLE,
    CYAN,
    GREEN,
    RED,
    ORANGE
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Zippto | Deep Analysis",
    page_icon="📊",
    layout="wide"
)

apply_theme()


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("📊 Deep Analysis")
st.caption(
    "Unit Economics | Night Performance | Experiment | Data Quality | CFO Decision"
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
    st.markdown("## Explore Business Performance in Depth")
    st.info(
        "👈 Select a city from the sidebar to access the detailed analysis."
    )
    st.stop()

if filtered.empty:
    st.warning(
        "No data matches your current filters. "
        "Please adjust the filters in the sidebar."
    )
    st.stop()


st.subheader(f"📍 Detailed Analysis: {selected_city}")

experiment = load_experiment()

# The experiment summary is overall, not city-specific.
tabs = st.tabs([
    "Unit Economics",
    "Night Performance",
    "Experiment",
    "Data Quality",
    "CFO Decision"
])


# ==================================================
# TAB 1: UNIT ECONOMICS
# ==================================================

with tabs[0]:

    st.markdown("### 💰 Unit Economics")

    metrics = calculate_metrics(filtered)

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Orders",
        f"{metrics['orders']:,}"
    )

    c2.metric(
        "GMV",
        currency(metrics["gmv"])
    )

    c3.metric(
        "Contribution",
        currency(metrics["contribution"])
    )

    c4.metric(
        "Contribution / Order",
        currency(metrics["contribution_per_order"])
    )

    st.divider()

    st.markdown("#### Contribution by Time Band")

    unit_data = (
        filtered.groupby("hour_band", observed=False)
        .agg(
            orders=("gmv", "size"),
            gmv=("gmv", "sum"),
            margin=("margin", "sum"),
            store_cost=("store_cost", "sum"),
            contribution=("contribution", "sum")
        )
        .reset_index()
    )

    unit_data["contribution_per_order"] = (
        unit_data["contribution"]
        / unit_data["orders"].replace(0, pd.NA)
    )

    unit_data["hour_band"] = unit_data["hour_band"].astype(str)

    unit_data = unit_data[
        unit_data["hour_band"].isin(
            ["00-04", "04-12", "12-18", "18-24"]
        )
    ].copy()

    unit_data["hour_band"] = pd.Categorical(
        unit_data["hour_band"],
        categories=["00-04", "04-12", "12-18", "18-24"],
        ordered=True
    )

    unit_data = unit_data.sort_values("hour_band")

    fig = px.bar(
        unit_data,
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

    st.markdown("#### Unit Economics Breakdown")

    display_unit = unit_data.copy()

    display_unit["GMV"] = display_unit["gmv"].apply(currency)
    display_unit["Margin"] = display_unit["margin"].apply(currency)
    display_unit["Store Cost"] = display_unit["store_cost"].apply(currency)
    display_unit["Contribution"] = display_unit["contribution"].apply(currency)
    display_unit["Contribution / Order"] = (
        display_unit["contribution_per_order"].apply(
            lambda x: currency(x) if pd.notna(x) else "—"
        )
    )

    st.dataframe(
        display_unit[
            [
                "hour_band",
                "orders",
                "GMV",
                "Margin",
                "Store Cost",
                "Contribution",
                "Contribution / Order"
            ]
        ].rename(columns={
            "hour_band": "Time Band",
            "orders": "Orders"
        }),
        use_container_width=True,
        hide_index=True
    )


# ==================================================
# TAB 2: NIGHT PERFORMANCE
# ==================================================

with tabs[1]:

    st.markdown("### 🌙 Night Performance")

    night = filtered[
        filtered["period"] == "Night"
    ]

    day = filtered[
        filtered["period"] == "Day"
    ]

    night_orders = len(night)
    day_orders = len(day)

    night_gmv = night["gmv"].sum()
    day_gmv = day["gmv"].sum()

    night_contribution = night["contribution"].sum()
    day_contribution = day["contribution"].sum()

    night_cpo = (
        night_contribution / night_orders
        if night_orders else 0
    )

    day_cpo = (
        day_contribution / day_orders
        if day_orders else 0
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Night Orders",
        f"{night_orders:,}"
    )

    c2.metric(
        "Night GMV",
        currency(night_gmv)
    )

    c3.metric(
        "Night Contribution / Order",
        currency(night_cpo)
    )

    st.divider()

    comparison = pd.DataFrame({
        "Period": ["Day", "Night"],
        "Orders": [day_orders, night_orders],
        "GMV": [day_gmv, night_gmv],
        "Contribution": [
            day_contribution,
            night_contribution
        ],
        "Contribution / Order": [
            day_cpo,
            night_cpo
        ]
    })

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            comparison,
            x="Period",
            y="Orders",
            color="Period",
            color_discrete_map={
                "Day": CYAN,
                "Night": PURPLE
            },
            title="Day vs Night Orders",
            text_auto=".2s"
        )

        fig.update_layout(showlegend=False)

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    with right:

        fig = px.bar(
            comparison,
            x="Period",
            y="Contribution / Order",
            color="Period",
            color_discrete_map={
                "Day": CYAN,
                "Night": PURPLE
            },
            title="Contribution per Order",
            text_auto=".2f"
        )

        fig.update_layout(showlegend=False)

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    st.markdown("#### Night vs Day Summary")

    st.dataframe(
        comparison,
        use_container_width=True,
        hide_index=True
    )

    if night_orders == 0:
        st.info(
            "No night orders are available under the current filters."
        )
    elif night_cpo < 0:
        st.warning(
            "Night contribution per order is negative. "
            "This indicates that the selected night-time orders "
            "are not covering the recorded variable costs."
        )
    elif night_cpo < day_cpo:
        st.info(
            "Night contribution per order is lower than daytime "
            "contribution per order."
        )
    else:
        st.success(
            "Night contribution per order is at least as high "
            "as daytime contribution per order."
        )


# ==================================================
# TAB 3: EXPERIMENT ANALYSIS
# ==================================================

with tabs[2]:

    st.markdown("### 🧪 Free Delivery Experiment")

    st.info(
        "These are overall experiment results across assigned users. "
        "They are not filtered by the selected city or dashboard filters."
    )

    if not experiment:

        st.warning(
            "Experiment summary could not be loaded. "
            "Check that experiment_summary.json is in the main project folder."
        )

    else:

        assigned = experiment.get("assigned_users", {})

        free_users = assigned.get("free_delivery", 0)
        control_users = assigned.get("control", 0)

        lift = experiment.get("night_orders_lift_pct", 0)

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Free Delivery Group",
            f"{free_users:,}"
        )

        c2.metric(
            "Control Group",
            f"{control_users:,}"
        )

        c3.metric(
            "Night Orders Lift",
            f"{lift:+.2f}%"
        )

        st.divider()

        st.markdown("#### Statistical Results")

        metrics_data = experiment.get("metrics", [])

        if metrics_data:

            metrics_df = pd.DataFrame(metrics_data)

            st.dataframe(
                metrics_df,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.warning("No experiment metrics found in the JSON file.")

        st.divider()

        st.markdown("#### Weekly Night Orders per Assigned User")

        weekly_data = experiment.get("weekly", [])

        if weekly_data:

            weekly_df = pd.DataFrame(weekly_data)

            required_weekly = [
                "week", "group", "orders_per_user"
            ]

            if all(col in weekly_df.columns for col in required_weekly):

                fig = px.line(
                    weekly_df,
                    x="week",
                    y="orders_per_user",
                    color="group",
                    markers=True,
                    color_discrete_map={
                        "control": CYAN,
                        "free_delivery": PURPLE
                    },
                    title="Weekly Experiment Performance"
                )

                fig.update_layout(
                    xaxis_title="Week",
                    yaxis_title="Night Orders per Assigned User"
                )

                st.plotly_chart(
                    style_chart(fig),
                    use_container_width=True
                )

            else:
                st.warning(
                    "Weekly experiment data has an unexpected format."
                )

        else:
            st.warning("No weekly experiment data found.")

        st.markdown("#### Experiment Interpretation")

        st.markdown(
            """
            - Night orders per assigned user increased by **14.85%**.
            - The increase in night-order frequency was statistically significant.
            - Any night-order conversion did not show a statistically significant improvement.
            - Night AOV did not show a statistically significant improvement.
            - Night contribution per assigned user decreased significantly.
            - All-period contribution per assigned user also decreased significantly.
            """
        )

        st.warning(
            "Higher night-order frequency does not automatically mean "
            "higher profitability. The contribution results show that "
            "the free-delivery treatment needs further financial evaluation."
        )

        method_note = experiment.get("method_note", "")

        if method_note:
            with st.expander("Experiment Methodology"):
                st.write(method_note)


# ==================================================
# TAB 4: DATA QUALITY
# ==================================================

with tabs[3]:

    st.markdown("### 🔍 Data Quality Analysis")

    st.caption(
        "The following checks apply to the current selected city "
        "and active filters, not the entire original dataset."
    )

    missing_count = int(filtered.isna().sum().sum())
    duplicate_count = int(filtered.duplicated().sum())
    row_count = len(filtered)
    column_count = len(filtered.columns)

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Rows Analysed",
        f"{row_count:,}"
    )

    c2.metric(
        "Columns",
        f"{column_count:,}"
    )

    c3.metric(
        "Missing Values",
        f"{missing_count:,}"
    )

    c4.metric(
        "Duplicate Rows",
        f"{duplicate_count:,}"
    )

    st.divider()

    st.markdown("#### Missing Values by Column")

    missing_by_column = (
        filtered.isna()
        .sum()
        .reset_index()
    )

    missing_by_column.columns = [
        "Column",
        "Missing Values"
    ]

    missing_by_column = missing_by_column.sort_values(
        "Missing Values",
        ascending=False
    )

    fig = px.bar(
        missing_by_column,
        x="Column",
        y="Missing Values",
        title="Missing Values in Current Selection",
        color="Missing Values",
        color_continuous_scale="Purples"
    )

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )

    st.markdown("#### Data Quality Summary")

    if missing_count == 0 and duplicate_count == 0:
        st.success(
            "No missing values or duplicate rows were detected "
            "in the current filtered selection."
        )
    else:
        st.warning(
            "Potential data-quality issues were detected. "
            "Review the missing-value and duplicate-row counts."
        )

    with st.expander("View missing-value details"):
        st.dataframe(
            missing_by_column,
            use_container_width=True,
            hide_index=True
        )


# ==================================================
# TAB 5: CFO DECISION
# ==================================================

with tabs[4]:

    st.markdown("### 🧾 CFO Decision Summary")

    st.caption(
        "Operational figures below use the selected city's current filters. "
        "Experiment findings are overall results."
    )

    metrics = calculate_metrics(filtered)

    night = filtered[
        filtered["period"] == "Night"
    ]

    day = filtered[
        filtered["period"] == "Day"
    ]

    night_orders = len(night)
    day_orders = len(day)

    night_contribution = night["contribution"].sum()
    day_contribution = day["contribution"].sum()

    night_cpo = (
        night_contribution / night_orders
        if night_orders else 0
    )

    day_cpo = (
        day_contribution / day_orders
        if day_orders else 0
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Selected City GMV",
        currency(metrics["gmv"])
    )

    c2.metric(
        "Selected City Contribution",
        currency(metrics["contribution"])
    )

    c3.metric(
        "Night Contribution / Order",
        currency(night_cpo)
    )

    st.divider()

    st.markdown("#### 1. Selected City Operational Assessment")

    if night_orders == 0:

        st.info(
            "There are no night orders in the current selection. "
            "A night-time unit economics assessment cannot be made."
        )

    elif night_cpo < 0:

        st.error(
            "Night-time contribution per order is negative. "
            "Review the economics before expanding night-time incentives."
        )

    elif night_cpo < day_cpo:

        st.warning(
            "Night-time contribution per order is positive but lower "
            "than daytime contribution. Review delivery and store costs."
        )

    else:

        st.success(
            "Night-time contribution per order is at least as high "
            "as daytime contribution in the current selection."
        )

    st.markdown("#### 2. Overall Experiment Assessment")

    if experiment:

        experiment_metrics = experiment.get("metrics", [])

        st.write(
            "The overall free-delivery experiment increased night orders "
            "per assigned user by 14.85%, but the contribution results "
            "were negative."
        )

        for item in experiment_metrics:

            metric_name = item.get("Metric", "")

            if metric_name in [
                "Night contribution / user (pre fixed store cost)",
                "All-period contribution / user (pre fixed store cost)"
            ]:

                st.warning(
                    f"{metric_name}: "
                    f"{item.get('Free minus control', 'Not available')} "
                    f"(p-value: {item.get('p-value', 'Not available')})"
                )

        st.info(
            "The conversion and AOV results were not statistically "
            "significant. Do not describe them as proven improvements."
        )

    else:

        st.warning(
            "Experiment summary is unavailable. "
            "Check experiment_summary.json."
        )

    st.markdown("#### 3. Recommended Business Actions")

    st.markdown(
        """
        **Recommendation 1 — Monitor profitability**

        Track contribution per order alongside night order growth.
        More orders alone do not establish a profitable outcome.

        **Recommendation 2 — Review delivery economics**

        Investigate delivery and store operating costs during night hours.

        **Recommendation 3 — Evaluate incentives carefully**

        The overall experiment showed higher night order frequency but
        lower contribution per assigned user. Reassess the economics
        before expanding the free-delivery offer.

        **Recommendation 4 — Continue monitoring**

        Track order frequency, conversion, AOV and contribution separately.
        Re-evaluate the results over a longer period.
        """
    )

    st.divider()

    st.markdown("#### Final CFO View")

    st.write(
        "The experiment increased night-time order frequency, "
        "but the measured contribution impact was negative. "
        "The business should prioritise profitable growth rather than "
        "order growth alone."
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Zippto Night Owl | Deep Analysis | "
    "City-level operational analysis and overall experiment findings."
)
