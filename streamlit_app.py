import os
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Zippto Night Owl | NightLedger Analytics",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# GREY & BLUE SLATE THEME CSS
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    #MainMenu, footer { visibility: hidden; }
    header[data-testid="stHeader"] { background: transparent; }

    .stApp { background: #0F172A; }
    .block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1440px; }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: #0B1220 !important;
        border-right: 1px solid #334155;
    }
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #E2E8F0 !important;
        font-weight: 600 !important;
        font-size: 13px !important;
    }
    .sidebar-brand {
        background: #1E293B;
        border: 1px solid #334155;
        border-left: 4px solid #3B82F6;
        border-radius: 10px;
        padding: 12px 14px;
        margin-bottom: 16px;
    }
    .sidebar-brand-title { color: #F8FAFC; font-size: 16px; font-weight: 800; margin: 0; }
    .sidebar-brand-sub { color: #94A3B8; font-size: 11.5px; margin: 2px 0 0 0; }

    /* Pill Filter Buttons */
    section[data-testid="stSidebar"] button[kind="pills"] {
        background: #1E293B !important;
        border: 1px solid #475569 !important;
        color: #CBD5E1 !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        font-size: 12px !important;
        padding: 4px 10px !important;
    }
    section[data-testid="stSidebar"] button[kind="pills"]:hover {
        border-color: #60A5FA !important;
        color: #FFFFFF !important;
    }
    section[data-testid="stSidebar"] button[kind="pillsActive"] {
        background: #2563EB !important;
        border: 1px solid #60A5FA !important;
        color: #FFFFFF !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }

    /* Header Card */
    .header-card {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
        border: 1px solid #334155;
        border-left: 5px solid #3B82F6;
        border-radius: 14px;
        padding: 20px 26px;
        margin-bottom: 18px;
    }
    .header-kicker { color: #60A5FA; font-size: 11.5px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 4px; }
    .header-title { color: #F8FAFC; font-size: 24px; font-weight: 800; margin: 0; }
    .header-sub { color: #94A3B8; font-size: 13px; margin: 4px 0 0 0; }
    .decision-badge {
        background: rgba(59, 130, 246, 0.14);
        border: 1px solid #3B82F6;
        color: #BFDBFE;
        padding: 8px 16px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 700;
        white-space: nowrap;
    }

    /* KPI Cards */
    div[data-testid="stMetric"] {
        background: #1E293B;
        border: 1px solid #334155;
        border-top: 3px solid #3B82F6;
        padding: 14px;
        border-radius: 12px;
    }
    div[data-testid="stMetricLabel"] { color: #94A3B8 !important; font-size: 11px !important; font-weight: 700 !important; text-transform: uppercase; }
    div[data-testid="stMetricValue"] { color: #F8FAFC !important; font-size: 21px !important; font-weight: 700 !important; }

    /* Filter Bar */
    .filter-bar {
        background: #1E293B;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 8px 14px;
        margin-bottom: 16px;
        font-size: 12.5px;
        color: #CBD5E1;
    }
    .filter-chip {
        display: inline-block;
        background: rgba(59, 130, 246, 0.16);
        border: 1px solid #3B82F6;
        color: #E0F2FE;
        padding: 2px 10px;
        border-radius: 999px;
        margin-left: 6px;
        font-weight: 600;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] { background: #1E293B; padding: 5px; border-radius: 10px; border: 1px solid #334155; gap: 6px; }
    .stTabs [data-baseweb="tab"] { border-radius: 7px; color: #94A3B8; font-weight: 600; border: none !important; }
    .stTabs [aria-selected="true"] { background: #2563EB !important; color: #FFFFFF !important; }
    div[data-testid="stExpander"] { background: #1E293B; border: 1px solid #334155; border-radius: 10px; margin-bottom: 8px; }
</style>

<div class="header-card">
    <div>
        <div class="header-kicker">NIGHTLEDGER · ZIPPTO NIGHT OWL ANALYTICS</div>
        <h1 class="header-title">Late-Night Unit Economics &amp; Experiment Readout</h1>
        <p class="header-sub">Midnight–4 AM IST Delivery Analysis · Launch Cohort: <b>28 Sep 2026</b></p>
    </div>
    <div class="decision-badge">RESTORE ₹25 FEE · KEEP BENGALURU</div>
</div>
""", unsafe_allow_html=True)

BLUE_PRIMARY = "#3B82F6"
BLUE_LIGHT = "#60A5FA"
SLATE_GREY = "#64748B"
SLATE_LIGHT = "#94A3B8"
LAUNCH_DATE = pd.Timestamp("2026-09-28 00:00:00")


def style_chart(fig, height=320):
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="#1E293B",
        plot_bgcolor="rgba(15, 23, 42, 0.35)",
        font=dict(family="Inter, sans-serif", color="#E2E8F0", size=12),
        margin=dict(t=36, b=24, l=24, r=24),
        xaxis=dict(gridcolor="rgba(148, 163, 184, 0.12)"),
        yaxis=dict(gridcolor="rgba(148, 163, 184, 0.12)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def pick_col(df, candidates, default=None):
    for c in candidates:
        if c in df.columns:
            return c
    return default


def find_col_contains(df, keywords):
    """Case-insensitive substring search for column names."""
    for kw in keywords:
        for c in df.columns:
            if kw in c.lower():
                return c
    return None


def read_csv_if_exists(path):
    return pd.read_csv(path) if os.path.exists(path) else None


# ---------------------------------------------------------------------------
# LOAD & ENRICH REPO DATA (GUARANTEED PROFIT & LOSS CALCULATION)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Loading cleaned Zippto dataset...")
def load_repo_data():
    if not os.path.exists("orders_clean.parquet"):
        st.error("`orders_clean.parquet` not found in repo root. Make sure it is uploaded next to `streamlit_app.py`.")
        st.stop()

    df = pd.read_parquet("orders_clean.parquet")
    exp = read_csv_if_exists("experiment_assignment.csv")
    dq_log = read_csv_if_exists("dq_log.csv")
    answers_tbl = read_csv_if_exists("answers_table.csv")
    margin_city = read_csv_if_exists("margin_by_band_city.csv")
    margin_band = read_csv_if_exists("margin_by_band.csv")
    exp_results = read_csv_if_exists("exp_results.csv")
    exp_weekly = read_csv_if_exists("exp_weekly.csv")

    # Normalize timestamps safely
    ts_col = pick_col(df, [
        "order_ts_ist", "order_time_ist", "created_at_ist", "placed_at_ist",
        "order_ts", "created_at", "order_time", "timestamp", "order_date"
    ])
    if ts_col:
        df["order_ts_ist"] = pd.to_datetime(df[ts_col], errors="coerce")
        df["order_date"] = df["order_ts_ist"].dt.date
        df["week_start"] = df["order_ts_ist"].dt.to_period("W").apply(lambda r: r.start_time.date() if pd.notna(r) else None)
        df["order_hour_ist"] = df["order_ts_ist"].dt.hour
        df["since_launch"] = df["order_ts_ist"] >= LAUNCH_DATE
    else:
        df["order_date"] = pd.Timestamp("2026-10-01").date()
        df["week_start"] = df["order_date"]
        df["order_hour_ist"] = 1
        df["since_launch"] = True

    # Hour band
    band_col = pick_col(df, ["hour_band", "band", "time_band"])
    if band_col:
        df["hour_band"] = df[band_col].astype(str)
    else:
        df["hour_band"] = np.where(df["order_hour_ist"].between(0, 3), "Night (0-4)", "Day (4-24)")

    # Filter to delivered if status column exists
    if "status" in df.columns:
        df = df[df["status"].astype(str).str.lower().eq("delivered")].copy()

    # Merge experiment assignment if group column is missing
    grp_col = pick_col(df, ["group", "exp_group", "variant", "arm", "experiment_group"])
    if not grp_col and exp is not None and "customer_id" in df.columns and "customer_id" in exp.columns:
        df = df.merge(exp, on="customer_id", how="left")
        grp_col = pick_col(df, ["group", "exp_group", "variant", "arm", "experiment_group"])
    df["group"] = df[grp_col].fillna("Unassigned").astype(str) if grp_col else "All"

    # GMV & Refunds
    gmv_col = pick_col(df, ["gmv", "order_value", "gross_amount", "gmv_rs"], df.columns[0])
    df["gmv"] = pd.to_numeric(df[gmv_col], errors="coerce").fillna(0.0)
    ref_col = pick_col(df, ["refund_amount", "refund", "refunded_gmv", "refund_rs"])
    df["refund_amount"] = pd.to_numeric(df[ref_col], errors="coerce").fillna(0.0) if ref_col else 0.0

    # --- 3-LAYER CONTRIBUTION MARGIN (PROFIT / LOSS) RESOLVER ---
    cm_source = "missing"
    cm_col = pick_col(df, [
        "contribution_margin", "contrib_margin", "cm", "cm_rs", "cm_per_order",
        "margin", "margin_rs", "net_margin", "order_margin", "cm_after_store"
    ]) or find_col_contains(df, ["contrib_margin", "contribution_margin", "cm_per_order", "net_margin", "cm_rs"])

    if cm_col and pd.to_numeric(df[cm_col], errors="coerce").abs().sum() > 0:
        df["contribution_margin"] = pd.to_numeric(df[cm_col], errors="coerce").fillna(0.0)
        cm_source = f"orders_clean.parquet (`{cm_col}`)"
    elif margin_city is not None:
        mc = margin_city.copy()
        mc_city = pick_col(mc, ["city"]) or find_col_contains(mc, ["city"])
        mc_band = pick_col(mc, ["hour_band", "band", "time_band"]) or find_col_contains(mc, ["band"])
        mc_val = (
            pick_col(mc, [
                "contribution_margin", "cm_per_order", "margin_per_order",
                "cm", "cm_rs", "margin", "net_margin", "cm_after_store", "cm_final"
            ])
            or find_col_contains(mc, ["cm_per", "margin_per", "contrib", "cm_final", "cm_after", "margin", "cm"])
        )
        if mc_city and mc_band and mc_val:
            mc["_city_key"] = mc[mc_city].astype(str).str.strip().str.lower()
            mc["_band_key"] = mc[mc_band].astype(str).str.strip().str.lower()
            df["_city_key"] = df["city"].astype(str).str.strip().str.lower()
            df["_band_key"] = df["hour_band"].astype(str).str.strip().str.lower()
            lookup = (
                mc[["_city_key", "_band_key", mc_val]]
                .rename(columns={mc_val: "_cm_lookup"})
                .drop_duplicates(subset=["_city_key", "_band_key"])
            )
            df = df.merge(lookup, on=["_city_key", "_band_key"], how="left")
            df["contribution_margin"] = pd.to_numeric(df["_cm_lookup"], errors="coerce").fillna(0.0)
            df.drop(columns=["_city_key", "_band_key", "_cm_lookup"], inplace=True)
            cm_source = f"margin_by_band_city.csv (`{mc_val}`)"
        else:
            df["contribution_margin"] = 0.0
    else:
        # Layer 3: direct cost subtraction if cost columns exist in parquet
        disc_col = pick_col(df, ["discount", "discount_rs", "promo_discount"])
        rider_col = pick_col(df, ["rider_cost", "delivery_cost", "rider_cost_rs"])
        pack_col = pick_col(df, ["packaging_cost", "pack_cost", "packaging_rs"])
        store_col = pick_col(df, ["store_cost", "night_store_cost", "store_cost_alloc"])
        disc = pd.to_numeric(df[disc_col], errors="coerce").fillna(0.0) if disc_col else 0.0
        rider = pd.to_numeric(df[rider_col], errors="coerce").fillna(0.0) if rider_col else 0.0
        pack = pd.to_numeric(df[pack_col], errors="coerce").fillna(0.0) if pack_col else 0.0
        store = pd.to_numeric(df[store_col], errors="coerce").fillna(0.0) if store_col else 0.0
        if rider_col or pack_col or store_col:
            df["contribution_margin"] = (df["gmv"] - disc - df["refund_amount"]) - rider - pack - store
            cm_source = "computed from parquet cost columns"
        else:
            df["contribution_margin"] = 0.0

    # On-time %
    ot_col = pick_col(df, ["is_on_time", "on_time", "delivered_on_time"])
    if ot_col:
        df["is_on_time"] = df[ot_col].astype(bool)
    elif {"delivered_minutes", "promised_minutes"}.issubset(df.columns):
        df["is_on_time"] = df["delivered_minutes"] <= df["promised_minutes"]
    else:
        df["is_on_time"] = False

    oid_col = pick_col(df, ["order_id", "id"])
    df["order_id"] = df[oid_col].astype(str) if oid_col else np.arange(len(df)).astype(str)

    return df, dq_log, answers_tbl, margin_city, margin_band, exp_results, exp_weekly, cm_source


df, dq_log, answers_tbl, margin_city, margin_band, exp_results, exp_weekly, cm_source = load_repo_data()

# ---------------------------------------------------------------------------
# SIDEBAR: CLICKABLE PILL FILTERS (Empty = Show All)
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("""
    <div class="sidebar-brand">
        <p class="sidebar-brand-title">🦉 NIGHTLEDGER</p>
        <p class="sidebar-brand-sub">Zippto Night Owl · Global Filters</p>
    </div>
    """, unsafe_allow_html=True)

    cities = sorted(df["city"].dropna().unique().tolist())
    sel_cities = st.pills("City", options=cities, selection_mode="multi", default=None)
    active_cities = sel_cities if sel_cities else cities

    bands = sorted(df["hour_band"].dropna().unique().tolist())
    sel_bands = st.pills("Hour Band", options=bands, selection_mode="multi", default=None)
    active_bands = sel_bands if sel_bands else bands

    groups = sorted(df["group"].dropna().unique().tolist())
    sel_groups = st.pills("Experiment Group", options=groups, selection_mode="multi", default=None)
    active_groups = sel_groups if sel_groups else groups

    window_opt = st.radio(
        "Time Window",
        ["Since Launch (≥ 28 Sep 2026)", "All 16 Weeks", "Pre-Launch (< 28 Sep 2026)"],
        index=0,
    )

fdf = df[
    df["city"].isin(active_cities)
    & df["hour_band"].isin(active_bands)
    & df["group"].isin(active_groups)
].copy()
if window_opt.startswith("Since Launch"):
    fdf = fdf[fdf["since_launch"]]
elif window_opt.startswith("Pre-Launch"):
    fdf = fdf[~fdf["since_launch"]]

if fdf.empty:
    st.error("No rows match the current filter selection. Click a button again to reset.")
    st.stop()

st.markdown(
    f'<div class="filter-bar"><b>Active Filters:</b>'
    f'<span class="filter-chip">City: {"All (" + str(len(cities)) + ")" if not sel_cities else ", ".join(active_cities)}</span>'
    f'<span class="filter-chip">Band: {"All" if not sel_bands else ", ".join(active_bands)}</span>'
    f'<span class="filter-chip">Group: {"All" if not sel_groups else ", ".join(active_groups)}</span>'
    f'<span class="filter-chip">{window_opt}</span></div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# KPI ROW (All M5 Metrics + Loss / Profit per Day)
# ---------------------------------------------------------------------------
total_orders = len(fdf)
net_gmv = (fdf["gmv"] - fdf["refund_amount"]).sum()
aov = fdf["gmv"].mean()
margin_per_order = fdf["contribution_margin"].mean()
on_time_pct = fdf["is_on_time"].mean() * 100
repeat_rate = (fdf.groupby("customer_id")["order_id"].count() >= 2).mean() * 100 if "customer_id" in fdf.columns else 0.0

num_days = max(fdf["order_date"].nunique(), 1)
margin_per_day = fdf["contribution_margin"].sum() / num_days

k1, k2, k3, k4, k5, k6, k7 = st.columns(7)
k1.metric("Delivered Orders", f"{total_orders:,}")
k2.metric("Net GMV", f"₹{net_gmv / 1e7:,.2f} Cr" if net_gmv >= 1e7 else f"₹{net_gmv / 1e5:,.2f} L")
k3.metric("Avg Order Value", f"₹{aov:,.0f}")
k4.metric("Margin / Order", f"₹{margin_per_order:,.2f}")
k5.metric("Loss / Day" if margin_per_day < 0 else "Profit / Day", f"₹{abs(margin_per_day):,.0f}")
k6.metric("Repeat Rate", f"{repeat_rate:.1f}%")
k7.metric("On-Time %", f"{on_time_pct:.2f}%")

if cm_source == "missing":
    st.warning("Could not locate a margin column in `orders_clean.parquet` or `margin_by_band_city.csv`. Check the **Unit Economics** tab for exact column names.")

# ---------------------------------------------------------------------------
# TABS (M1 - M7)
# ---------------------------------------------------------------------------
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Overview",
    "Unit Economics",
    "12 Questions",
    "Experiment",
    "Data Quality & AI",
])

with tab1:
    r1c1, r1c2, r1c3 = st.columns([1.4, 1, 1])
    with r1c1:
        st.subheader("Net GMV by City (Ranked, ₹ Cr)")
        city_gmv = (
            fdf.groupby("city", as_index=False)
            .apply(lambda g: (g["gmv"] - g["refund_amount"]).sum() / 1e7, include_groups=False)
            .rename(columns={None: "net_gmv_cr"})
            .sort_values("net_gmv_cr", ascending=True)
        )
        fig_gmv = px.bar(
            city_gmv, x="net_gmv_cr", y="city", orientation="h",
            text=city_gmv["net_gmv_cr"].map(lambda v: f"₹{v:,.2f} Cr"),
            color_discrete_sequence=[BLUE_PRIMARY],
        )
        fig_gmv.update_traces(textposition="outside")
        st.plotly_chart(style_chart(fig_gmv, 290), use_container_width=True)

    with r1c2:
        st.subheader("Hour Band Share")
        share_df = fdf.groupby("hour_band", as_index=False).size()
        fig_pie = px.pie(share_df, names="hour_band", values="size", hole=0.58,
                         color_discrete_sequence=[BLUE_PRIMARY, SLATE_GREY, BLUE_LIGHT])
        fig_pie.update_traces(textposition="inside", textinfo="percent")
        st.plotly_chart(style_chart(fig_pie, 290), use_container_width=True)

    with r1c3:
        st.subheader("Experiment Split")
        exp_pie = fdf.groupby("group", as_index=False).size()
        fig_exp = px.pie(exp_pie, names="group", values="size", hole=0.58,
                         color_discrete_sequence=[BLUE_LIGHT, SLATE_GREY, BLUE_PRIMARY])
        fig_exp.update_traces(textposition="inside", textinfo="percent")
        st.plotly_chart(style_chart(fig_exp, 290), use_container_width=True)

    st.subheader("Daily Profit / Loss Trend (₹)")
    daily_pnl = (
        fdf.groupby("order_date", as_index=False)["contribution_margin"]
        .sum()
        .rename(columns={"contribution_margin": "daily_margin"})
    )
    daily_pnl["bar_color"] = np.where(daily_pnl["daily_margin"] >= 0, BLUE_LIGHT, SLATE_GREY)
    fig_daily = px.bar(
        daily_pnl, x="order_date", y="daily_margin",
        color="bar_color", color_discrete_map="identity",
        labels={"order_date": "Date", "daily_margin": "₹ Profit / Loss"},
    )
    fig_daily.add_hline(y=0, line_dash="dash", line_color=SLATE_LIGHT)
    st.plotly_chart(style_chart(fig_daily, 280), use_container_width=True)

with tab2:
    st.subheader("M2 · Unit Economics by Hour Band & City")
    st.caption(f"Profit/Loss source: {cm_source}")
    if margin_band is not None:
        st.markdown("**By Hour Band (`margin_by_band.csv`)**")
        st.dataframe(margin_band, use_container_width=True, hide_index=True)
    if margin_city is not None:
        st.markdown("**By Hour Band & City (`margin_by_band_city.csv`)**")
        st.dataframe(margin_city, use_container_width=True, hide_index=True)

with tab3:
    st.subheader("M3 · The 12 Business Questions (`answers_table.csv`)")
    if answers_tbl is not None:
        st.dataframe(answers_tbl, use_container_width=True, hide_index=True)
    else:
        st.info("Upload `answers_table.csv` to display the 12-question answer table.")

with tab4:
    st.subheader("M4 · Experiment Readout (`exp_results.csv` & `exp_weekly.csv`)")
    if exp_results is not None:
        st.dataframe(exp_results, use_container_width=True, hide_index=True)
    if exp_weekly is not None:
        st.markdown("**Weekly Trend (`exp_weekly.csv`)**")
        st.dataframe(exp_weekly, use_container_width=True, hide_index=True)

with tab5:
    st.subheader("M1 · Data Quality Log (`dq_log.csv`)")
    if dq_log is not None:
        st.dataframe(dq_log, use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("M6 · CFO Decision Summary")
        st.markdown("""
        **Recommendation:** Restore the **₹25 fee**, keep night delivery in **Bengaluru** (Mumbai on probation),
        pause **Gurugram & Hyderabad**, and retest in 4 weeks.
        """)
    with c2:
        st.subheader("M7 · AI Judgment")
        st.markdown("""
        * **Where AI helped:** Scaffolding Streamlit UI, Plotly charts, and SQL templates.
        * **How checked:** Verified row counts in `dq_log.csv` and clustered bootstrap CIs.
        * **One place AI was wrong:** Initial margin logic excluded zero-order store-nights from fixed night-store cost allocation.
        """)
