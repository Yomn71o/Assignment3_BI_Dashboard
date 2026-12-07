"""Executive BI Dashboard: Coffee Shop Sales (Jan-Jun 2023).

Run locally:  streamlit run app.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Coffee Shop Executive Dashboard",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_PATH = Path(__file__).parent / "data" / "coffee_shop_sales.csv"
WEEKDAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
STORE_COLORS = {"Astoria": "#6F4E37", "Hell's Kitchen": "#C8A27A", "Lower Manhattan": "#2E5E4E"}
PLOTLY_TEMPLATE = "plotly_white"


# ---------------------------------------------------------------------------
# Data loading & preprocessing (cached)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Loading sales data...")
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)

    # Type parsing
    df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
    df["hour"] = pd.to_datetime(df["transaction_time"], format="%H:%M:%S", errors="coerce").dt.hour

    # Missing values / invalid rows: drop rows that cannot be used for revenue analysis
    df = df.dropna(subset=["transaction_date", "hour", "transaction_qty", "unit_price"])
    df = df[(df["transaction_qty"] > 0) & (df["unit_price"] >= 0)].copy()
    for col in ["store_location", "product_category", "product_type", "product_detail"]:
        df[col] = df[col].fillna("Unknown").astype(str).str.strip()

    # Calculated columns (derived only from the dataset's own fields)
    df["hour"] = df["hour"].astype(np.int64)
    df["revenue"] = (df["transaction_qty"] * df["unit_price"]).round(2)
    df["weekday"] = pd.Categorical(
        df["transaction_date"].dt.day_name(), categories=WEEKDAY_ORDER, ordered=True
    )
    df["month"] = df["transaction_date"].dt.to_period("M").dt.to_timestamp()
    return df.reset_index(drop=True)


df = load_data(DATA_PATH)

# ---------------------------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------------------------
st.sidebar.title("☕ Filters")

min_date = df["transaction_date"].min().date()
max_date = df["transaction_date"].max().date()
date_range = st.sidebar.date_input(
    "Date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)
# date_input returns a single date while the user is mid-selection
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date = end_date = date_range[0] if isinstance(date_range, (tuple, list)) else date_range

stores = sorted(df["store_location"].unique())
sel_stores = st.sidebar.multiselect("Store location", stores, default=stores)

categories = sorted(df["product_category"].unique())
sel_categories = st.sidebar.multiselect("Product category", categories, default=categories)

hour_min, hour_max = int(df["hour"].min()), int(df["hour"].max())
sel_hours = st.sidebar.slider(
    "Hour of day", min_value=hour_min, max_value=hour_max, value=(hour_min, hour_max)
)

st.sidebar.caption(
    f"Source: `data/{DATA_PATH.name}` · {len(df):,} transactions · "
    f"{min_date:%d %b %Y} – {max_date:%d %b %Y}"
)


def apply_filters(frame: pd.DataFrame, start, end) -> pd.DataFrame:
    mask = (
        frame["transaction_date"].between(pd.Timestamp(start), pd.Timestamp(end))
        & frame["store_location"].isin(sel_stores)
        & frame["product_category"].isin(sel_categories)
        & frame["hour"].between(sel_hours[0], sel_hours[1])
    )
    return frame.loc[mask]


filtered_df = apply_filters(df, start_date, end_date)

# Empty-state handling
if filtered_df.empty:
    st.warning("No transactions match the current filters. Widen the date range or select more stores/categories.")
    st.stop()

# Comparison basis for KPI deltas (same store/category/hour filters):
#   1) the equally long period right before the selection, when the data covers it;
#   2) otherwise the 2nd half of the selection vs its 1st half.
period_days = (pd.Timestamp(end_date) - pd.Timestamp(start_date)).days + 1
prev_end = pd.Timestamp(start_date) - pd.Timedelta(days=1)
prev_start = prev_end - pd.Timedelta(days=period_days - 1)
if prev_start >= pd.Timestamp(min_date):
    cmp_cur, cmp_prev = filtered_df, apply_filters(df, prev_start, prev_end)
    delta_label = f"vs prev. {period_days}d"
elif period_days >= 2:
    midpoint = pd.Timestamp(start_date) + pd.Timedelta(days=period_days // 2)
    cmp_prev = filtered_df[filtered_df["transaction_date"] < midpoint]
    cmp_cur = filtered_df[filtered_df["transaction_date"] >= midpoint]
    delta_label = "2nd vs 1st half"
else:
    cmp_cur = cmp_prev = filtered_df.iloc[0:0]
    delta_label = ""
has_prev = not cmp_prev.empty and not cmp_cur.empty

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.title("Coffee Shop Sales · Executive Dashboard")
st.caption(
    f"{start_date:%d %b %Y} – {end_date:%d %b %Y} ({period_days} days) · "
    f"{len(sel_stores)} store(s) · {len(sel_categories)} categor{'y' if len(sel_categories) == 1 else 'ies'} · "
    f"{sel_hours[0]:02d}:00–{sel_hours[1]:02d}:59"
)

# ---------------------------------------------------------------------------
# KPI cards
# ---------------------------------------------------------------------------
def kpis(frame: pd.DataFrame) -> dict:
    days = max(frame["transaction_date"].nunique(), 1)
    revenue = frame["revenue"].sum()
    tx = frame["transaction_id"].nunique()
    return {
        "revenue": revenue,
        "transactions": tx,
        "avg_ticket": revenue / tx if tx else 0.0,
        "items": frame["transaction_qty"].sum(),
        "rev_per_day": revenue / days,
    }


def pct_delta(key: str) -> str | None:
    if not has_prev or prev[key] == 0:
        return None
    return f"{(now[key] - prev[key]) / prev[key]:+.1%} {delta_label}"


def compact(value: float, prefix: str = "") -> str:
    """Short number format so KPI cards stay readable on narrow screens."""
    for divisor, suffix in ((1e6, "M"), (1e3, "K")):
        if abs(value) >= divisor:
            return f"{prefix}{value / divisor:,.1f}{suffix}"
    return f"{prefix}{value:,.0f}"


cur = kpis(filtered_df)
now, prev = (kpis(cmp_cur), kpis(cmp_prev)) if has_prev else ({}, {})

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Revenue", compact(cur["revenue"], "$"), pct_delta("revenue"),
          help=f"${cur['revenue']:,.2f}")
c2.metric("Transactions", compact(cur["transactions"]), pct_delta("transactions"),
          help=f"{cur['transactions']:,} transactions")
c3.metric("Avg. Ticket", f"${cur['avg_ticket']:,.2f}", pct_delta("avg_ticket"))
c4.metric("Items Sold", compact(cur["items"]), pct_delta("items"),
          help=f"{cur['items']:,} units")

# Business target: daily revenue vs the dataset-wide daily average (benchmark)
benchmark_rev_per_day = df["revenue"].sum() / df["transaction_date"].nunique()
c5.metric(
    "Revenue / Day",
    compact(cur["rev_per_day"], "$"),
    f"{(cur['rev_per_day'] - benchmark_rev_per_day) / benchmark_rev_per_day:+.1%} vs H1 avg",
    help=f"Benchmark: H1-2023 all-store average of ${benchmark_rev_per_day:,.0f}/day",
)
if delta_label.startswith("2nd"):
    st.caption("ℹ️ Deltas compare the 2nd half of the selected period with the 1st half "
               "(the data has no equally long period before the selection).")

# ---------------------------------------------------------------------------
# Automated insight callouts
# ---------------------------------------------------------------------------
store_rev = filtered_df.groupby("store_location")["revenue"].sum().sort_values(ascending=False)
cat_rev = filtered_df.groupby("product_category")["revenue"].sum().sort_values(ascending=False)
type_rev = filtered_df.groupby("product_type")["revenue"].sum().sort_values(ascending=False)
hour_rev = filtered_df.groupby("hour")["revenue"].sum()
total_rev = cur["revenue"]

top_cat_share = cat_rev.iloc[0] / total_rev
peak_hour = int(hour_rev.idxmax())
peak_window_share = hour_rev.loc[peak_hour - 1 : peak_hour + 1].sum() / total_rev

insight_lines = [
    f"**Top category:** {cat_rev.index[0]} drives **{top_cat_share:.0%}** of revenue (${cat_rev.iloc[0]:,.0f}).",
    f"**Peak hour:** {peak_hour:02d}:00 – the 3-hour window around it delivers **{peak_window_share:.0%}** of sales.",
    f"**Best seller:** {type_rev.index[0]} (${type_rev.iloc[0]:,.0f}); "
    f"**weakest product type:** {type_rev.index[-1]} (${type_rev.iloc[-1]:,.0f}).",
]
if len(store_rev) > 1:
    gap = (store_rev.iloc[0] - store_rev.iloc[-1]) / store_rev.iloc[-1]
    insight_lines.insert(
        0,
        f"**Top store:** {store_rev.index[0]} (${store_rev.iloc[0]:,.0f}) leads "
        f"{store_rev.index[-1]} by **{gap:.1%}**.",
    )

st.info("💡 **Automated insights**\n\n" + "\n".join(f"- {line}" for line in insight_lines))

monthly = filtered_df.groupby("month")["revenue"].sum().sort_index()
if len(monthly) >= 2:
    mom = (monthly.iloc[-1] - monthly.iloc[-2]) / monthly.iloc[-2]
    label = f"{monthly.index[-1]:%b %Y} vs {monthly.index[-2]:%b %Y}"
    if mom < 0:
        st.warning(f"📉 **Revenue risk:** revenue fell **{mom:.1%}** month-over-month ({label}). Check whether the last month is partial or demand softened.")
    else:
        st.success(f"📈 **Growth:** revenue grew **{mom:+.1%}** month-over-month ({label}).")
if top_cat_share > 0.40 and len(cat_rev) > 1:
    st.warning(f"⚠️ **Concentration risk:** over 40% of revenue depends on a single category ({cat_rev.index[0]}).")

# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
st.divider()

# 1. Trend chart ------------------------------------------------------------
left, right = st.columns([3, 1])
left.subheader("📈 Revenue trend")
grain = right.radio("Granularity", ["Daily", "Weekly", "Monthly"], index=1, horizontal=True)
freq = {"Daily": "D", "Weekly": "W-MON", "Monthly": "MS"}[grain]

trend = (
    filtered_df.set_index("transaction_date")
    .groupby("store_location")["revenue"]
    .resample(freq, label="left", closed="left")
    .sum()
    .reset_index()
)
fig_trend = px.area(
    trend,
    x="transaction_date",
    y="revenue",
    color="store_location",
    color_discrete_map=STORE_COLORS,
    labels={"transaction_date": "Date", "revenue": "Revenue ($)", "store_location": "Store"},
    template=PLOTLY_TEMPLATE,
)
fig_trend.update_layout(hovermode="x unified", legend=dict(orientation="h", y=1.1), margin=dict(t=30, b=10))
fig_trend.update_yaxes(tickprefix="$", separatethousands=True)
st.plotly_chart(fig_trend, width="stretch")

# 2. Comparison + 3. Drilldown ----------------------------------------------
col_a, col_b = st.columns(2)

with col_a:
    st.subheader("🏪 Category revenue by store")
    comp = (
        filtered_df.groupby(["product_category", "store_location"], as_index=False)["revenue"].sum()
    )
    cat_order = comp.groupby("product_category")["revenue"].sum().sort_values().index.tolist()
    fig_bar = px.bar(
        comp,
        x="revenue",
        y="product_category",
        color="store_location",
        orientation="h",
        barmode="group",
        category_orders={"product_category": cat_order[::-1]},
        color_discrete_map=STORE_COLORS,
        labels={"revenue": "Revenue ($)", "product_category": "", "store_location": "Store"},
        template=PLOTLY_TEMPLATE,
    )
    fig_bar.update_layout(height=480, legend=dict(orientation="h", y=1.08), margin=dict(t=30, b=10))
    fig_bar.update_xaxes(tickprefix="$", separatethousands=True)
    st.plotly_chart(fig_bar, width="stretch")

with col_b:
    st.subheader("🔍 Product drilldown")
    tree = filtered_df.groupby(
        ["product_category", "product_type", "product_detail"], as_index=False
    )["revenue"].sum()
    fig_tree = px.treemap(
        tree,
        path=[px.Constant("All products"), "product_category", "product_type", "product_detail"],
        values="revenue",
        color="product_category",
        color_discrete_sequence=px.colors.qualitative.Safe,
        template=PLOTLY_TEMPLATE,
    )
    fig_tree.update_traces(
        texttemplate="%{label}<br>$%{value:,.0f}",
        hovertemplate="<b>%{label}</b><br>Revenue: $%{value:,.0f}<br>Share of parent: %{percentParent:.1%}<extra></extra>",
    )
    fig_tree.update_layout(height=480, margin=dict(t=30, l=0, r=0, b=10), coloraxis_showscale=False)
    st.plotly_chart(fig_tree, width="stretch")

# 4. Relationship chart: daily transactions vs revenue (OLS) ----------------
col_c, col_d = st.columns(2)

with col_c:
    st.subheader("📊 Daily traffic vs revenue")
    daily = filtered_df.groupby(["transaction_date", "store_location"], as_index=False).agg(
        transactions=("transaction_id", "nunique"), revenue=("revenue", "sum")
    )
    fig_scatter = px.scatter(
        daily,
        x="transactions",
        y="revenue",
        color="store_location",
        trendline="ols" if len(daily) >= 3 else None,
        color_discrete_map=STORE_COLORS,
        hover_data={"transaction_date": "|%d %b %Y"},
        labels={"transactions": "Transactions per day", "revenue": "Revenue per day ($)", "store_location": "Store"},
        template=PLOTLY_TEMPLATE,
        opacity=0.7,
    )
    fig_scatter.update_layout(height=430, legend=dict(orientation="h", y=1.1), margin=dict(t=30, b=10))
    fig_scatter.update_yaxes(tickprefix="$", separatethousands=True)
    st.plotly_chart(fig_scatter, width="stretch")
    st.caption("OLS slope ≈ revenue added per extra transaction; a steeper line means a higher average ticket.")

with col_d:
    st.subheader("🕗 Revenue by weekday & hour")
    heat = (
        filtered_df.groupby(["weekday", "hour"], observed=True)["revenue"].sum().reset_index()
    )
    heat_pivot = heat.pivot(index="weekday", columns="hour", values="revenue").reindex(
        [d for d in WEEKDAY_ORDER if d in heat["weekday"].astype(str).unique()]
    )
    fig_heat = px.imshow(
        heat_pivot,
        color_continuous_scale=["#F3E9DC", "#C8A27A", "#6F4E37"],
        aspect="auto",
        labels={"x": "Hour of day", "y": "", "color": "Revenue ($)"},
        template=PLOTLY_TEMPLATE,
    )
    fig_heat.update_layout(height=430, margin=dict(t=30, b=10))
    st.plotly_chart(fig_heat, width="stretch")

# ---------------------------------------------------------------------------
# Data export
# ---------------------------------------------------------------------------
st.divider()
with st.expander(f"📥 Explore & export filtered data ({len(filtered_df):,} rows)"):
    export_cols = [
        "transaction_id", "transaction_date", "transaction_time", "transaction_qty",
        "store_id", "store_location", "product_id", "unit_price",
        "product_category", "product_type", "product_detail", "revenue",
    ]
    export_df = filtered_df[export_cols].copy()
    export_df["transaction_date"] = export_df["transaction_date"].dt.date
    st.dataframe(export_df.head(1000), width="stretch", hide_index=True)
    st.caption("Preview shows the first 1,000 rows; the download contains every filtered row. "
               "`revenue` = `transaction_qty` × `unit_price`.")
    st.download_button(
        "Download filtered data (CSV)",
        data=export_df.to_csv(index=False).encode("utf-8"),
        file_name=f"coffee_sales_{start_date:%Y%m%d}_{end_date:%Y%m%d}.csv",
        mime="text/csv",
        type="primary",
    )
