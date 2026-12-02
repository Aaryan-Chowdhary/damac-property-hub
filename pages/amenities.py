"""Amenities Directory page."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from database import (
    AMENITY_CATEGORIES,
    create_or_get_amenity,
    delete_amenity,
    get_all_amenities,
    get_all_projects,
    link_amenity_to_project,
)
from utils.styles import make_badge_html, render_hero


def render() -> None:
    """Render the shared Amenities Directory page."""
    render_hero(
        "LIFESTYLE & FACILITIES CATALOG",
        "AMENITIES DIRECTORY",
        "Browse standardized DAMAC amenities across all 13 categories, create custom amenities, and assign them to projects.",
    )

    amenities = get_all_amenities()
    projects = get_all_projects()

    f1, f2 = st.columns([1.5, 1.5])
    with f1:
        q = st.text_input("Search amenities", placeholder="Search pool, gym, spa, golf...")
    with f2:
        cat_filter = st.multiselect("Filter by Category", AMENITY_CATEGORIES)

    filtered = [
        a
        for a in amenities
        if (not q.strip() or q.strip().lower() in (a["name"] + " " + (a.get("description") or "")).lower())
        and (not cat_filter or a["category"] in cat_filter)
    ]

    st.caption(f"Showing {len(filtered)} of {len(amenities)} directory amenities")

    if filtered:
        df = pd.DataFrame(
            [
                {
                    "ID": a["id"],
                    "Amenity": a["name"],
                    "Category": a["category"],
                    "Description": a.get("description") or "",
                    "Custom": "Yes" if a["is_custom"] else "Standard",
                    "Linked Projects": a["project_count"],
                }
                for a in filtered
            ]
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Category badge breakdown
        with st.expander("🏷️ View Grouped by Category", expanded=False):
            for cat in AMENITY_CATEGORIES:
                items = [a for a in filtered if a["category"] == cat]
                if items:
                    badges = " ".join(make_badge_html(f"{i['name']} ({i['project_count']})", "badge-gold") for i in items)
                    st.markdown(f"**{cat}:** {badges}", unsafe_allow_html=True)

    c1, c2 = st.columns(2, gap="large")
    with c1:
        with st.form("add_directory_amenity"):
            st.subheader("➕ Add Custom Amenity")
            a_name = st.text_input("Amenity Name *", placeholder="e.g., Private Heliport")
            a_cat = st.selectbox("Category", AMENITY_CATEGORIES)
            a_desc = st.text_area("Description", height=80)
            link_projs = st.multiselect(
                "Immediately Link to Projects (optional)",
                options=[p["id"] for p in projects],
                format_func=lambda pid: next(p["name"] for p in projects if p["id"] == pid),
            )
            if st.form_submit_button("💾 Save Amenity to Directory", type="primary"):
                if not a_name.strip():
                    st.error("Amenity name is required.")
                else:
                    aid = create_or_get_amenity(a_name.strip(), a_cat, a_desc.strip(), is_custom=True)
                    for pid in link_projs:
                        link_amenity_to_project(pid, aid)
                    st.success(f"Amenity '{a_name.strip()}' saved.")
                    st.rerun()

    with c2:
        with st.form("manage_directory_amenity"):
            st.subheader("🔗 Link or Remove Amenity")
            if amenities and projects:
                sel_aid = st.selectbox(
                    "Choose Amenity",
                    options=[a["id"] for a in amenities],
                    format_func=lambda aid: next(f"[{a['category']}] {a['name']}" for a in amenities if a["id"] == aid),
                )
                sel_pid = st.selectbox(
                    "Link to Project",
                    options=[p["id"] for p in projects],
                    format_func=lambda pid: next(p["name"] for p in projects if p["id"] == pid),
                )
                b_link, b_del = st.columns(2)
                if b_link.form_submit_button("🔗 Link to Project", type="primary"):
                    link_amenity_to_project(sel_pid, sel_aid)
                    st.success("Amenity linked to project.")
                    st.rerun()
                if b_del.form_submit_button("🗑️ Delete Amenity"):
                    delete_amenity(sel_aid)
                    st.success("Amenity removed from directory.")
                    st.rerun()
            else:
                st.form_submit_button("Unavailable", disabled=True)
