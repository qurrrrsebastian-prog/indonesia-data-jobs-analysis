"""Indonesia Data Jobs — Interactive Streamlit Dashboard.

Bintang-5 conversion of the original ``analyzer.py`` batch script into an
interactive Ocean-Blue themed dashboard. The existing analysis logic
(``load_jobs`` and ``count_skills``) is reused unchanged; this module only
adds the Streamlit UI, SQLite-backed search history, input sanitization,
result caching, and a loading skeleton.

Run with: ``streamlit run app.py``
"""
from __future__ import annotations

import hashlib
import math
import os
import sys
from typing import Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import plotly.express as px
import streamlit as st

from core.database import (
    init_db,
    save_query,
    get_history,
    cache_result,
    get_cached_result,
)
from core.security import sanitize_input, generate_session_id
from core.theme import inject_phase1_theme, show_loading_skeleton
from data.seeder import seed_jobs

# Reuse the original batch-script analysis logic (no rewrite).
from analyzer import load_jobs, count_skills, LEVEL_ORDER

CYAN: str = "#38bdf8"
BLUE_SCALE: List[str] = ["#0c4a6e", "#0ea5e9", "#38bdf8", "#7dd3fc"]


st.set_page_config(
    page_title="Indonesia Data Jobs Dashboard",
    page_icon="📊",
    layout="wide",
)
inject_phase1_theme()


def inject_ui_layout_fixes() -> None:
    """Inject layout-only CSS (no color changes).

    Fixes metric-label/value truncation, gives charts breathing room, and
    makes the 4 KPI cards reflow into a 2x2 grid on mobile (<768px).
    """
    st.markdown(
        """
        <style>
            /* KPI cards: never truncate label or value text */
            [data-testid="stMetricLabel"],
            [data-testid="stMetricLabel"] p,
            [data-testid="stMetricLabel"] > div {
                white-space: normal !important;
                overflow: visible !important;
                text-overflow: clip !important;
                font-size: 0.85rem !important;
                line-height: 1.2 !important;
            }
            [data-testid="stMetricValue"] {
                white-space: normal !important;
                overflow: visible !important;
                text-overflow: clip !important;
                font-size: 1.5rem !important;
            }
            /* Give the chart tabs a little internal padding */
            [data-testid="stTabs"] [data-baseweb="tab-panel"] {
                padding-top: 0.75rem !important;
            }
            /* Mobile: KPI cards become a 2x2 grid instead of 1x4 stack */
            @media (max-width: 768px) {
                [data-testid="stHorizontalBlock"] {
                    flex-wrap: wrap !important;
                    gap: 0.5rem !important;
                }
                [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
                    flex: 1 1 45% !important;
                    min-width: 45% !important;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


inject_ui_layout_fixes()


@st.cache_resource
def _bootstrap() -> bool:
    """Initialize the database and seed dummy data once per process.

    Returns:
        True on success; False is never returned but kept for caching clarity.
    """
    try:
        init_db()
        seed_jobs()
        return True
    except Exception as exc:  # pragma: no cover - defensive
        st.warning(f"Bootstrap warning: {exc}")
        return False


@st.cache_data(show_spinner=False)
def get_jobs() -> Optional[pd.DataFrame]:
    """Load the jobs dataset (cached), reusing ``analyzer.load_jobs``.

    Returns:
        Jobs DataFrame with ``salary_avg``, or None on failure.
    """
    try:
        return load_jobs()
    except Exception as exc:  # pragma: no cover - defensive
        st.error(f"Gagal memuat data: {exc}")
        return None


def apply_filters(
    df: pd.DataFrame,
    titles: List[str],
    locations: List[str],
    levels: List[str],
    salary_range: tuple,
    keyword: str,
) -> pd.DataFrame:
    """Filter the jobs DataFrame by the sidebar selections.

    Args:
        df: Full jobs dataset.
        titles: Selected job titles (empty = all).
        locations: Selected locations (empty = all).
        levels: Selected experience levels (empty = all).
        salary_range: (min, max) average salary in Rupiah.
        keyword: Sanitized free-text keyword matched against title/skills.

    Returns:
        Filtered DataFrame (a copy).
    """
    try:
        out = df.copy()
        if titles:
            out = out[out["job_title"].isin(titles)]
        if locations:
            out = out[out["location"].isin(locations)]
        if levels:
            out = out[out["experience_level"].isin(levels)]
        out = out[
            (out["salary_avg"] >= salary_range[0]) & (out["salary_avg"] <= salary_range[1])
        ]
        if keyword:
            mask = (
                out["job_title"].str.contains(keyword, case=False, na=False)
                | out["required_skills"].str.contains(keyword, case=False, na=False)
                | out["company"].str.contains(keyword, case=False, na=False)
            )
            out = out[mask]
        return out
    except Exception as exc:  # pragma: no cover - defensive
        st.error(f"Filter gagal: {exc}")
        return df


def build_summary(df: pd.DataFrame) -> Dict[str, object]:
    """Compute the headline metrics for a filtered DataFrame.

    Args:
        df: Filtered jobs data.

    Returns:
        Dict of summary metrics used by the KPI cards and history log.
    """
    try:
        if df.empty:
            return {"total": 0, "avg_salary": 0.0, "top_skill": "-", "remote_pct": 0.0}
        skills = count_skills(df)
        top_skill = skills.most_common(1)[0][0] if skills else "-"
        remote = int((df["location"] == "Remote").sum())
        return {
            "total": int(len(df)),
            "avg_salary": float(df["salary_avg"].mean()),
            "top_skill": top_skill,
            "remote_pct": round(remote / len(df) * 100, 1),
        }
    except Exception as exc:  # pragma: no cover - defensive
        st.error(f"Ringkasan gagal: {exc}")
        return {"total": 0, "avg_salary": 0.0, "top_skill": "-", "remote_pct": 0.0}


def render_skill_chart(df: pd.DataFrame) -> None:
    """Render the top-10 in-demand skills bar chart."""
    try:
        top10 = count_skills(df).most_common(10)
        if not top10:
            st.info("Tidak ada skill untuk ditampilkan.")
            return
        skills, counts = zip(*top10)
        fig = px.bar(
            x=list(skills),
            y=list(counts),
            labels={"x": "Skill", "y": "Jumlah Lowongan"},
            title="Top 10 Skill Paling Dicari",
            color=list(counts),
            color_continuous_scale=BLUE_SCALE,
        )
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            coloraxis_showscale=False,
            height=420,
            margin=dict(t=60, l=20, r=20, b=90),
            xaxis_title="Skill",
            yaxis_title="Jumlah Lowongan",
            title_x=0.0,
        )
        fig.update_xaxes(tickangle=-30, automargin=True)
        st.plotly_chart(fig, width="stretch")
    except Exception as exc:  # pragma: no cover - defensive
        st.error(f"Grafik skill gagal: {exc}")


def render_salary_chart(df: pd.DataFrame) -> None:
    """Render average salary per experience level."""
    try:
        present = [lvl for lvl in LEVEL_ORDER if lvl in df["experience_level"].unique()]
        means = [df.loc[df["experience_level"] == lvl, "salary_avg"].mean() / 1e6 for lvl in present]
        fig = px.bar(
            x=present,
            y=means,
            labels={"x": "Level Pengalaman", "y": "Gaji Rata-rata (juta Rp)"},
            title="Gaji Rata-rata per Level",
            color=present,
            color_discrete_sequence=BLUE_SCALE,
        )
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
            height=420,
            margin=dict(t=60, l=20, r=20, b=60),
            xaxis_title="Level Pengalaman",
            yaxis_title="Gaji Rata-rata (juta Rp)",
            title_x=0.0,
        )
        fig.update_xaxes(tickangle=0, automargin=True)
        st.plotly_chart(fig, width="stretch")
    except Exception as exc:  # pragma: no cover - defensive
        st.error(f"Grafik gaji gagal: {exc}")


def render_location_chart(df: pd.DataFrame) -> None:
    """Render job counts per location."""
    try:
        counts = df["location"].value_counts().sort_values()
        fig = px.bar(
            x=counts.values,
            y=counts.index,
            orientation="h",
            labels={"x": "Jumlah Lowongan", "y": "Lokasi"},
            title="Lowongan per Lokasi",
            color=counts.values,
            color_continuous_scale=BLUE_SCALE,
        )
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            coloraxis_showscale=False,
            height=420,
            margin=dict(t=60, l=20, r=20, b=40),
            xaxis_title="Jumlah Lowongan",
            yaxis_title="Lokasi",
            title_x=0.0,
        )
        fig.update_yaxes(automargin=True)
        st.plotly_chart(fig, width="stretch")
    except Exception as exc:  # pragma: no cover - defensive
        st.error(f"Grafik lokasi gagal: {exc}")


def render_sidebar_history() -> None:
    """Render the recent-search-history expander in the sidebar."""
    try:
        with st.sidebar.expander("🕒 Recent History", expanded=False):
            history = get_history(limit=5)
            if not history:
                st.caption("Belum ada riwayat pencarian.")
                return
            for row in history:
                st.markdown(
                    f"**{row.get('timestamp', '')[:16]}**  \n"
                    f"{row.get('query', '')}  \n"
                    f"<span style='color:#94a3b8'>{row.get('result_summary', '')}</span>",
                    unsafe_allow_html=True,
                )
    except Exception as exc:  # pragma: no cover - defensive
        st.sidebar.caption(f"History error: {exc}")


def main() -> None:
    """Render the full interactive dashboard."""
    _bootstrap()

    if "session_id" not in st.session_state:
        st.session_state["session_id"] = generate_session_id()
    session_id: str = st.session_state["session_id"]

    st.title("📊 Indonesia Data Jobs Dashboard")
    st.caption("Analisis pasar kerja Data Analyst Indonesia — interaktif & real-time.")

    placeholder = st.empty()
    with placeholder.container():
        show_loading_skeleton("Memuat dataset lowongan...")
    df = get_jobs()
    placeholder.empty()

    if df is None or df.empty:
        st.error("Dataset tidak tersedia. Periksa data/jobs.csv atau generator.")
        return

    # ---- Sidebar filters -------------------------------------------------
    st.sidebar.header("🔎 Filter")
    titles = st.sidebar.multiselect("Posisi", sorted(df["job_title"].unique()))
    locations = st.sidebar.multiselect("Lokasi", sorted(df["location"].unique()))
    levels = st.sidebar.multiselect("Level Pengalaman", LEVEL_ORDER)

    sal_min = math.floor(df["salary_avg"].min())
    sal_max = math.ceil(df["salary_avg"].max())
    salary_range = st.sidebar.slider(
        "Rentang Gaji Rata-rata (Rp)",
        min_value=sal_min,
        max_value=sal_max,
        value=(sal_min, sal_max),
        step=500_000,
        format="Rp %d",
    )
    raw_keyword = st.sidebar.text_input("Kata kunci (skill/posisi/perusahaan)", "")
    keyword = sanitize_input(raw_keyword, max_length=80)

    render_sidebar_history()

    # ---- Apply filters ---------------------------------------------------
    filtered = apply_filters(df, titles, locations, levels, salary_range, keyword)

    # ---- Cache + history -------------------------------------------------
    cache_key = hashlib.sha256(
        f"{titles}|{locations}|{levels}|{salary_range}|{keyword}".encode("utf-8")
    ).hexdigest()
    summary = get_cached_result(cache_key)
    if summary is None:
        summary = build_summary(filtered)
        cache_result(cache_key, summary)

    query_desc = (
        f"titles={titles or 'all'}, loc={locations or 'all'}, "
        f"level={levels or 'all'}, kw='{keyword}'"
    )
    result_desc = (
        f"{summary['total']} lowongan | avg Rp {summary['avg_salary'] / 1e6:.1f} jt | "
        f"top: {summary['top_skill']}"
    )
    save_query(query_desc, result_desc, session_id)

    # ---- KPI cards -------------------------------------------------------
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Lowongan", f"{summary['total']}")
    c2.metric("Gaji Rata-rata", f"Rp {summary['avg_salary'] / 1e6:.1f} jt")
    c3.metric("Skill Teratas", summary["top_skill"])
    c4.metric("Remote", f"{summary['remote_pct']:.0f}%")

    if filtered.empty:
        st.warning("Tidak ada lowongan yang cocok dengan filter ini.")
        return

    # ---- Charts ----------------------------------------------------------
    st.divider()
    st.subheader("📈 Analisis Visual")
    tab_skill, tab_salary, tab_loc = st.tabs(
        ["📊 Skill Demand", "💰 Salary by Level", "📍 Lokasi"]
    )
    with tab_skill:
        render_skill_chart(filtered)
    with tab_salary:
        render_salary_chart(filtered)
    with tab_loc:
        render_location_chart(filtered)

    # ---- Data table ------------------------------------------------------
    st.divider()
    st.subheader("📋 Detail Lowongan")
    display_cols = [
        "job_title", "company", "location", "experience_level",
        "salary_min", "salary_max", "required_skills",
    ]
    st.dataframe(
        filtered[display_cols].reset_index(drop=True),
        width="stretch",
        height=400,
    )

    st.caption(f"Session: {session_id} • Total dataset: {len(df)} lowongan")


if __name__ == "__main__":
    main()
