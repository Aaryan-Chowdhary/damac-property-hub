"""Main Dashboard page for DAMAC Property Hub."""

from __future__ import annotations

import os
from typing import Any, Dict, List

import pandas as pd
import streamlit as st

from database import (
    BEDROOM_OPTIONS,
    CONSTRUCTION_STATUS_OPTIONS,
    PROPERTY_TYPE_OPTIONS,
    SALES_STATUS_OPTIONS,
    get_all_projects,
    get_dashboard_metrics,
)
from utils.helpers import display_or_unverified, format_aed, resolve_upload_path
from utils.styles import make_badge_html, render_hero


def open_project_profile(project_id: int) -> None:
    """Navigate directly to the dedicated project profile view."""
    st.session_state["selected_project_id"] = project_id
    st.session_state["current_page"] = "Project Profile"
    st.rerun()


def render_project_card(project: Dict[str, Any], key_prefix: str = "dash") -> None:
    """Render a luxury dark-navy & gold project card with click-to-open action."""
    resolved_img = resolve_upload_path(project.get("image_path"))
    if resolved_img is not None:
        st.image(str(resolved_img), use_container_width=True)

    price_val = project.get("starting_price") or project.get("min_config_price")
    price_text = format_aed(price_val, fallback="Price: Not verified")
    if price_text != "Price: Not verified":
        price_text = f"From {price_text}"

    sales_badge = make_badge_html(project.get("sales_status") or "Sales status unverified")
    const_badge = make_badge_html(project.get("construction_status") or "Construction status unverified")

    location_str = display_or_unverified(project.get("community") or project.get("exact_location"))
    ptype_str = display_or_unverified(project.get("project_type"))
    handover_str = display_or_unverified(project.get("expected_handover_date"))
    updated_str = (project.get("updated_at") or "")[:10] or "Not verified"

    st.markdown(
        f"""
        <div class="project-card">
            <div class="project-card-body">
                <div class="project-card-title">{project['name']}</div>
                <div class="project-card-loc">📍 {location_str}</div>
                <div class="badge-row">{sales_badge} {const_badge}</div>
                <div class="project-price">{price_text}</div>
                <div class="project-meta-row">
                    <span class="project-meta-label">Property Type</span>
                    <span>{ptype_str}</span>
                </div>
                <div class="project-meta-row">
                    <span class="project-meta-label">Handover</span>
                    <span>{handover_str}</span>
                </div>
                <div class="project-meta-row" style="border-bottom:none;">
                    <span class="project-meta-label">Last Updated</span>
                    <span>{updated_str}</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button(
        f"Open {project['name']} Profile →",
        key=f"{key_prefix}_open_proj_{project['id']}",
        use_container_width=True,
        type="primary",
    ):
        open_project_profile(project["id"])


def filter_projects(
    projects: List[Dict[str, Any]],
    search_query: str,
    sales_filter: List[str],
    construction_filter: List[str],
    location_filter: List[str],
    property_type_filter: List[str],
    bedroom_filter: List[str],
    price_range: tuple[int, int],
    include_unverified_price: bool,
) -> List[Dict[str, Any]]:
    """Apply search & multi-dimensional filters to projects."""
    q = (search_query or "").strip().lower()
    min_p, max_p = price_range
    filtered = []

    for p in projects:
        if q:
            haystack = " ".join(
                str(p.get(k) or "")
                for k in (
                    "name",
                    "community",
                    "exact_location",
                    "description",
                    "project_type",
                    "property_category",
                    "building_cluster_info",
                )
            ).lower()
            if q not in haystack:
                continue

        if sales_filter and p.get("sales_status") not in sales_filter:
            continue

        if construction_filter and p.get("construction_status") not in construction_filter:
            continue

        if location_filter:
            comm = p.get("community") or "Not verified"
            if comm not in location_filter:
                continue

        if property_type_filter:
            cfg_types = [t.strip() for t in (p.get("config_property_types") or "").split(",") if t.strip()]
            proj_type_text = (p.get("project_type") or "").lower()
            matched_pt = any(pt in cfg_types or pt.lower() in proj_type_text for pt in property_type_filter)
            if not matched_pt:
                continue

        if bedroom_filter:
            cfg_beds = [b.strip() for b in (p.get("bedroom_list") or "").split(",") if b.strip()]
            if not any(b in cfg_beds for b in bedroom_filter):
                continue

        price = p.get("starting_price") or p.get("min_config_price")
        if price is None or float(price) <= 0:
            if not include_unverified_price:
                continue
        else:
            if not (min_p <= float(price) <= max_p):
                continue

        filtered.append(p)

    return filtered


def render() -> None:
    """Render the Main Dashboard page."""
    render_hero(
        "PRIVATE PORTFOLIO INTELLIGENCE",
        "DAMAC PROPERTY HUB",
        "Centralized command center for verified DAMAC Properties developments, pricing, unit configurations, and documents.",
    )

    metrics = get_dashboard_metrics()
    projects = get_all_projects()

    # Top KPI Strip
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    kpis = [
        (c1, "Total Projects", str(metrics["total_projects"]), "Tracked in SQLite"),
        (c2, "Off-Plan", str(metrics["off_plan_projects"]), "Active launches"),
        (c3, "Ready to Move In", str(metrics["ready_projects"]), "Ready / Completed"),
        (c4, "Under Construction", str(metrics["under_construction_projects"]), "Active build / near completion"),
        (
            c5,
            "Available Units",
            str(metrics["total_available_units"]),
            "Verified live inventory" if metrics["total_available_units"] > 0 else "0 verified (awaiting sheet)",
        ),
        (
            c6,
            "Recently Updated",
            str(len(projects[:4])),
            projects[0]["name"] if projects else "None",
        ),
    ]
    for col, label, val, note in kpis:
        with col:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-label">{label}</div>
                    <div class="kpi-value">{val}</div>
                    <div class="kpi-note">{note}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

    # Search & Filter Controls
    with st.expander("🔍 Search & Filter Portfolio", expanded=True):
        f_col1, f_col2, f_col3 = st.columns([2, 1.5, 1.5])
        with f_col1:
            search_q = st.text_input(
                "Search projects",
                placeholder="Search by name, community, location, or description...",
                key="dash_search",
            )
        with f_col2:
            sales_f = st.multiselect(
                "Sales Status",
                options=SALES_STATUS_OPTIONS,
                default=[],
                key="dash_sales_filter",
            )
        with f_col3:
            const_f = st.multiselect(
                "Construction Status",
                options=CONSTRUCTION_STATUS_OPTIONS,
                default=[],
                key="dash_const_filter",
            )

        f_col4, f_col5, f_col6 = st.columns([1.4, 1.4, 1.4])
        all_locations = sorted({p.get("community") or "Not verified" for p in projects})
        with f_col4:
            loc_f = st.multiselect("Location / Community", options=all_locations, default=[], key="dash_loc_filter")
        with f_col5:
            ptype_f = st.multiselect("Property Type", options=PROPERTY_TYPE_OPTIONS, default=[], key="dash_ptype_filter")
        with f_col6:
            bed_f = st.multiselect("Bedrooms", options=BEDROOM_OPTIONS, default=[], key="dash_bed_filter")

        verified_prices = [
            float(p.get("starting_price") or p.get("min_config_price"))
            for p in projects
            if (p.get("starting_price") or p.get("min_config_price"))
        ]
        max_known_price = int(max(verified_prices)) if verified_prices else 10_000_000
        slider_max = max(max_known_price, 10_000_000)

        p_col1, p_col2 = st.columns([2.2, 1])
        with p_col1:
            price_range = st.slider(
                "Starting Price Range (AED)",
                min_value=0,
                max_value=slider_max,
                value=(0, slider_max),
                step=50_000,
                format="AED %d",
                key="dash_price_slider",
            )
        with p_col2:
            st.markdown("<div style='height:1.65rem;'></div>", unsafe_allow_html=True)
            include_unverified = st.checkbox(
                "Include projects with unverified price",
                value=True,
                key="dash_include_unverified_price",
            )

    filtered = filter_projects(
        projects,
        search_query=search_q,
        sales_filter=sales_f,
        construction_filter=const_f,
        location_filter=loc_f,
        property_type_filter=ptype_f,
        bedroom_filter=bed_f,
        price_range=price_range,
        include_unverified_price=include_unverified,
    )

    hdr_col1, hdr_col2 = st.columns([3, 1])
    with hdr_col1:
        st.subheader(f"Featured & Active Projects ({len(filtered)} shown)")
    with hdr_col2:
        if st.button("➕ Add New Project", use_container_width=True, key="dash_quick_add"):
            st.session_state["current_page"] = "Add New Project"
            st.rerun()

    if not filtered:
        st.info("No projects match your current search and filter criteria. Try clearing one or more filters.")
    else:
        for i in range(0, len(filtered), 2):
            cols = st.columns(2, gap="large")
            for idx, col in enumerate(cols):
                if i + idx < len(filtered):
                    with col:
                        render_project_card(filtered[i + idx], key_prefix="dash")

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

    # Recently Updated Summary
    with st.expander("🕒 Recently Updated Projects Log", expanded=False):
        if projects:
            recent_rows = [
                {
                    "Project": p["name"],
                    "Community": display_or_unverified(p.get("community")),
                    "Published Starting Price": format_aed(p.get("starting_price")),
                    "Sales Status": p.get("sales_status"),
                    "Construction Status": p.get("construction_status"),
                    "Handover": display_or_unverified(p.get("expected_handover_date")),
                    "Last Verified": display_or_unverified(p.get("info_last_verified")),
                    "Last Updated": p.get("updated_at"),
                }
                for p in projects[:8]
            ]
            st.dataframe(pd.DataFrame(recent_rows), use_container_width=True, hide_index=True)
        else:
            st.info("No projects available yet.")
