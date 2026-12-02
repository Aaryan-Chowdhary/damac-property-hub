"""Price History tracking & visualization page."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from database import (
    add_price_history_entry,
    get_all_projects,
    get_price_history,
    get_unit_configurations,
    today_iso,
)
from utils.helpers import format_aed
from utils.styles import render_hero


def render() -> None:
    """Render Price History page with Plotly chart and manual/auto logs."""
    render_hero(
        "PRICING AUDIT TRAIL",
        "PRICE HISTORY",
        "Every starting price or configuration price update automatically preserves previous pricing with dates and sources.",
    )

    projects = get_all_projects()
    if not projects:
        st.info("No projects available yet.")
        return

    history = get_price_history()

    f1, f2 = st.columns([1.5, 1.5])
    with f1:
        f_proj = st.multiselect("Filter by Project", [p["name"] for p in projects], key="ph_proj_filter")
    with f2:
        f_q = st.text_input("Search Unit Configuration / Notes", placeholder="e.g., 1BR, Studio, Starting Price", key="ph_search")

    filtered = [
        h
        for h in history
        if (not f_proj or h["project_name"] in f_proj)
        and (
            not f_q.strip()
            or f_q.strip().lower() in (h["unit_configuration_label"] + " " + (h.get("notes") or "")).lower()
        )
    ]

    if filtered:
        df = pd.DataFrame(
            [
                {
                    "ID": h["id"],
                    "Project": h["project_name"],
                    "Unit Configuration": h["unit_configuration_label"],
                    "Previous Price (AED)": h.get("previous_price_aed"),
                    "New Price (AED)": h["new_price_aed"],
                    "Change (AED)": (
                        (h["new_price_aed"] - h["previous_price_aed"])
                        if h.get("previous_price_aed") is not None
                        else None
                    ),
                    "Date of Change": h["change_date"],
                    "Notes": h.get("notes") or "",
                    "Source": h.get("source_url") or "Not specified",
                }
                for h in filtered
            ]
        )

        # Chart visualization
        st.subheader("Price Trend & Timeline")
        chart_df = df.copy()
        chart_df["Series"] = chart_df["Project"] + " — " + chart_df["Unit Configuration"]
        chart_df = chart_df.sort_values(["Date of Change", "ID"])

        fig = px.line(
            chart_df,
            x="Date of Change",
            y="New Price (AED)",
            color="Series",
            markers=True,
            hover_data=["Previous Price (AED)", "Notes", "Source"],
        )
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(13,24,52,0.65)",
            font_color="#F4F6FA",
            yaxis_title="Price (AED)",
            xaxis_title="Date",
            legend_title="Project & Configuration",
        )
        st.plotly_chart(fig, use_container_width=True)

        st.subheader(f"Price History Log ({len(df)} records)")
        display_df = df.copy()
        display_df["Previous Price (AED)"] = display_df["Previous Price (AED)"].apply(
            lambda v: format_aed(v, fallback="Initial Entry") if pd.notna(v) else "Initial Entry"
        )
        display_df["New Price (AED)"] = display_df["New Price (AED)"].apply(format_aed)
        display_df["Change (AED)"] = display_df["Change (AED)"].apply(
            lambda v: f"{v:+,.0f} AED" if pd.notna(v) else "—"
        )
        st.dataframe(display_df, use_container_width=True, hide_index=True)
    else:
        st.info("No price history records match your filters.")

    st.divider()
    with st.expander("➕ Record Historical Price Entry Manually"):
        with st.form("manual_price_history_form"):
            m1, m2 = st.columns(2)
            with m1:
                pid = st.selectbox(
                    "Project *",
                    options=[p["id"] for p in projects],
                    format_func=lambda x: next(p["name"] for p in projects if p["id"] == x),
                )
                configs = get_unit_configurations(pid)
                cfg_options = ["Project Starting Price"] + [f"{c['unit_type']} ({c['property_type']})" for c in configs]
                cfg_label = st.selectbox("Unit Configuration", cfg_options)
                change_dt = st.text_input("Date of Change (YYYY-MM-DD)", value=today_iso())
            with m2:
                prev_p = st.number_input("Previous Price (AED, 0 if unknown)", min_value=0.0, value=0.0, step=10000.0)
                new_p = st.number_input("New Price (AED) *", min_value=0.0, value=0.0, step=10000.0)
                src_url = st.text_input("Source URL", placeholder="https://...")
            notes = st.text_input("Notes", placeholder="e.g., Phase 2 release price revision")
            if st.form_submit_button("💾 Save Price History Entry", type="primary"):
                if new_p <= 0:
                    st.error("New Price must be greater than 0 AED.")
                else:
                    add_price_history_entry(
                        pid,
                        cfg_label,
                        prev_p if prev_p > 0 else None,
                        new_p,
                        change_date=change_dt.strip() or today_iso(),
                        notes=notes.strip(),
                        source_url=src_url.strip(),
                    )
                    st.success("Price history entry saved.")
                    st.rerun()
