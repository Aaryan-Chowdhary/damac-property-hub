"""Amenities Directory page with project visibility, filtering, and 1-click project jump."""

from __future__ import annotations

from typing import Any, Dict, List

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
    """Render the shared Amenities Directory page showing exact linked projects."""
    render_hero(
        "LIFESTYLE & FACILITIES CATALOG",
        "AMENITIES DIRECTORY",
        "Filter amenities by keyword, category, or project to see exactly which DAMAC projects offer them.",
    )

    amenities = get_all_amenities()
    projects = get_all_projects()

    # Compact 1-row filter toolbar
    f1, f2, f3 = st.columns([1.4, 1.3, 1.3])
    with f1:
        q = st.text_input("Search amenities", placeholder="Search pool, gym, spa, golf...", key="am_search")
    with f2:
        cat_filter = st.multiselect("Filter by Category", AMENITY_CATEGORIES, key="am_cat_filter")
    with f3:
        proj_filter = st.multiselect("Filter by Project", [p["name"] for p in projects], key="am_proj_filter")

    filtered: List[Dict[str, Any]] = []
    for a in amenities:
        if q.strip() and q.strip().lower() not in (a["name"] + " " + (a.get("description") or "")).lower():
            continue
        if cat_filter and a["category"] not in cat_filter:
            continue
        linked_names = [lp["name"] for lp in a.get("linked_projects", [])]
        if proj_filter and not any(pn in linked_names for pn in proj_filter):
            continue
        filtered.append(a)

    # Match projects summary right below filters
    matched_projects_map: Dict[int, Dict[str, Any]] = {}
    for a in filtered:
        for lp in a.get("linked_projects", []):
            if proj_filter and lp["name"] not in proj_filter:
                continue
            entry = matched_projects_map.setdefault(
                lp["id"],
                {"id": lp["id"], "name": lp["name"], "amenities": []},
            )
            entry["amenities"].append(a["name"])

    st.caption(
        f"Showing **{len(filtered)}** of {len(amenities)} amenities across "
        f"**{len(matched_projects_map)}** matching project(s)"
    )

    if filtered:
        # Put Amenity Name & Projects right at the front (no leading ID column clipping!)
        df = pd.DataFrame(
            [
                {
                    "Amenity": a["name"],
                    "Category": a["category"],
                    "Projects With Amenity": a.get("linked_project_names") or "None linked",
                    "Count": a["project_count"],
                    "Description": a.get("description") or "",
                    "Source": "Custom" if a["is_custom"] else "Standard",
                }
                for a in filtered
            ]
        )
        st.dataframe(
            df,
            width="stretch",
            hide_index=True,
            column_config={
                "Amenity": st.column_config.TextColumn("Amenity", width="medium"),
                "Category": st.column_config.TextColumn("Category", width="small"),
                "Projects With Amenity": st.column_config.TextColumn("Projects With Amenity", width="medium"),
                "Count": st.column_config.NumberColumn("Projects", width="small"),
                "Description": st.column_config.TextColumn("Description", width="large"),
            },
        )

        # Interactive Matching Projects Panel with 1-click jump
        if matched_projects_map:
            st.markdown("### 🏙️ Projects Offering These Amenities")
            proj_lookup = {p["id"]: p for p in projects}
            matched_list = sorted(matched_projects_map.values(), key=lambda x: (-len(x["amenities"]), x["name"]))
            cols = st.columns(min(len(matched_list), 2), gap="medium")
            for idx, mp in enumerate(matched_list):
                p_info = proj_lookup.get(mp["id"], {})
                with cols[idx % len(cols)]:
                    badges = " ".join(make_badge_html(an, "badge-gold") for an in mp["amenities"][:8])
                    extra = f" +{len(mp['amenities']) - 8} more" if len(mp["amenities"]) > 8 else ""
                    st.markdown(
                        f"""
                        <div class="project-card">
                            <div class="project-card-body">
                                <div class="project-card-head">
                                    <div>
                                        <div class="project-card-title">{mp['name']}</div>
                                        <div class="project-card-loc">📍 {p_info.get('community') or 'Dubai'} • {len(mp['amenities'])} matching</div>
                                    </div>
                                </div>
                                <div class="badge-row">{badges}</div>
                                <div class="kpi-note">{extra}</div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button(f"Open {mp['name']} Profile →", key=f"am_open_{mp['id']}", width="stretch"):
                        st.session_state["selected_project_id"] = mp["id"]
                        st.session_state["current_page"] = "Project Profile"
                        st.rerun()
    else:
        st.info("No amenities match your current filters.")

    st.divider()
    t_add, t_manage = st.tabs(["➕ Add Custom Amenity", "🔗 Link or Delete Amenity"])
    with t_add:
        with st.form("add_directory_amenity"):
            c1, c2 = st.columns(2)
            with c1:
                a_name = st.text_input("Amenity Name *", placeholder="e.g., Private Heliport")
                a_cat = st.selectbox("Category", AMENITY_CATEGORIES)
            with c2:
                link_projs = st.multiselect(
                    "Link to Projects",
                    options=[p["id"] for p in projects],
                    format_func=lambda pid: next(p["name"] for p in projects if p["id"] == pid),
                )
                a_desc = st.text_input("Short Description")
            if st.form_submit_button("💾 Save Amenity to Directory", type="primary"):
                if not a_name.strip():
                    st.error("Amenity name is required.")
                else:
                    aid = create_or_get_amenity(a_name.strip(), a_cat, a_desc.strip(), is_custom=True)
                    for pid in link_projs:
                        link_amenity_to_project(pid, aid)
                    st.success(f"Amenity '{a_name.strip()}' saved.")
                    st.rerun()

    with t_manage:
        with st.form("manage_directory_amenity"):
            if amenities and projects:
                m1, m2 = st.columns(2)
                with m1:
                    sel_aid = st.selectbox(
                        "Choose Amenity",
                        options=[a["id"] for a in amenities],
                        format_func=lambda aid: next(f"[{a['category']}] {a['name']}" for a in amenities if a["id"] == aid),
                    )
                with m2:
                    sel_pid = st.selectbox(
                        "Link to Project",
                        options=[p["id"] for p in projects],
                        format_func=lambda pid: next(p["name"] for p in projects if p["id"] == pid),
                    )
                b_link, b_del = st.columns(2)
                if b_link.form_submit_button("🔗 Link Amenity to Project", type="primary"):
                    link_amenity_to_project(sel_pid, sel_aid)
                    st.success("Amenity linked to project.")
                    st.rerun()
                if b_del.form_submit_button("🗑️ Delete Amenity"):
                    delete_amenity(sel_aid)
                    st.success("Amenity removed from directory.")
                    st.rerun()
            else:
                st.form_submit_button("Unavailable", disabled=True)
