"""Project Comparison Tool (2 to 4 DAMAC projects side-by-side)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from database import (
    get_all_projects,
    get_payment_plans,
    get_project_amenities,
    get_unit_configurations,
)
from utils.helpers import display_or_unverified, format_aed
from utils.styles import render_hero


def render() -> None:
    """Render side-by-side comparison for 2 to 4 projects."""
    render_hero(
        "SIDE-BY-SIDE ADVISORY",
        "COMPARE PROJECTS",
        "Compare 2, 3, or 4 DAMAC developments across pricing, sizes, payment plans, handovers, amenities, and connectivity.",
    )

    projects = get_all_projects()
    if len(projects) < 2:
        st.info("At least 2 projects are required in the database to compare.")
        return

    default_names = [p["name"] for p in projects[: min(4, len(projects))]]
    selected_names = st.multiselect(
        "Select 2 to 4 projects to compare",
        options=[p["name"] for p in projects],
        default=default_names,
        max_selections=4,
    )

    if len(selected_names) < 2:
        st.warning("Please select at least 2 projects (up to 4) to view the comparison table.")
        return

    selected_projects = [next(p for p in projects if p["name"] == n) for n in selected_names]

    rows_dict: dict[str, list[str]] = {
        "Attribute": [
            "Location / Community",
            "Exact Location",
            "Published Starting Price",
            "Property Types",
            "Unit Sizes (sq. ft.)",
            "Payment Plans",
            "Expected Handover Date",
            "Construction Status",
            "Sales Status",
            "Amenities Summary",
            "Nearby Landmarks & Airports",
            "Last Verified",
        ]
    }

    chart_rows = []
    for p in selected_projects:
        configs = get_unit_configurations(p["id"])
        plans = get_payment_plans(p["id"])
        amenities = get_project_amenities(p["id"])

        areas = [
            val
            for c in configs
            for val in (c.get("min_area_sqft"), c.get("max_area_sqft"))
            if val is not None and float(val) > 0
        ]
        size_str = f"{min(areas):,.0f} – {max(areas):,.0f} sq. ft." if areas else "Not verified"

        plan_strs = []
        for pl in plans:
            plan_strs.append(
                f"{pl['plan_name']} ({pl['booking_pct']:.0f}% / {pl['during_construction_pct']:.0f}% / {pl['on_handover_pct']:.0f}%)"
            )
        plan_summary = " | ".join(plan_strs) if plan_strs else "Not verified"

        am_summary = (
            f"{len(amenities)} verified (" + ", ".join(a["name"] for a in amenities[:6]) + (", ..." if len(amenities) > 6 else "") + ")"
            if amenities
            else "Not verified"
        )

        landmarks_parts = [
            x
            for x in (
                p.get("nearby_metro"),
                p.get("nearby_malls"),
                p.get("nearby_airports"),
                p.get("major_roads"),
            )
            if x and x.strip()
        ]
        landmarks_str = "; ".join(landmarks_parts) if landmarks_parts else "Not verified"

        sp_val = p.get("starting_price") or p.get("min_config_price")
        rows_dict[p["name"]] = [
            display_or_unverified(p.get("community")),
            display_or_unverified(p.get("exact_location")),
            format_aed(sp_val),
            display_or_unverified(p.get("project_type")),
            size_str,
            plan_summary,
            display_or_unverified(p.get("expected_handover_date")),
            display_or_unverified(p.get("construction_status")),
            display_or_unverified(p.get("sales_status")),
            am_summary,
            landmarks_str,
            display_or_unverified(p.get("info_last_verified")),
        ]

        if sp_val and float(sp_val) > 0:
            chart_rows.append({"Project": p["name"], "Published Starting Price (AED)": float(sp_val)})

    comp_df = pd.DataFrame(rows_dict)
    st.dataframe(comp_df, use_container_width=True, hide_index=True, height=470)

    st.download_button(
        "⬇ Download Comparison Table (CSV)",
        data=comp_df.to_csv(index=False).encode("utf-8"),
        file_name="damac_project_comparison.csv",
        mime="text/csv",
    )

    if chart_rows:
        st.subheader("Published Starting Price Comparison (AED)")
        fig = px.bar(
            pd.DataFrame(chart_rows),
            x="Project",
            y="Published Starting Price (AED)",
            text="Published Starting Price (AED)",
            color="Project",
            color_discrete_sequence=["#D4AF37", "#3B82F6", "#10B981", "#E8C75A"],
        )
        fig.update_traces(texttemplate="AED %{text:,.0f}", textposition="outside")
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(13,24,52,0.65)",
            font_color="#F4F6FA",
            showlegend=False,
            yaxis_title="AED",
        )
        st.plotly_chart(fig, use_container_width=True)
