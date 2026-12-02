"""Main Dashboard — Sleek Real Estate Inventory Command Center."""

from __future__ import annotations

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


def render_project_card(project: Dict[str, Any], key_prefix: str = "dash", show_image: bool = True) -> None:
    """Render a compact, scannable inventory project card."""
    if show_image:
        resolved_img = resolve_upload_path(project.get("image_path"))
        if resolved_img is not None:
            st.image(str(resolved_img), width="stretch")

    price_val = project.get("starting_price") or project.get("min_config_price")
    price_text = format_aed(price_val, fallback="Price: Not verified")
    if price_text != "Price: Not verified":
        price_text = f"From {price_text}"

    sales_badge = make_badge_html(project.get("sales_status") or "Sales status unverified")
    const_badge = make_badge_html(project.get("construction_status") or "Construction status unverified")

    location_str = display_or_unverified(project.get("community") or project.get("exact_location"))
    ptype_str = display_or_unverified(project.get("project_type"))
    handover_str = display_or_unverified(project.get("expected_handover_date"))
    beds_str = display_or_unverified(project.get("bedroom_list"))
    plan_str = display_or_unverified(project.get("primary_payment_plan"))

    st.markdown(
        f"""
        <div class="project-card">
            <div class="project-card-body">
                <div class="project-card-head">
                    <div>
                        <div class="project-card-title">{project['name']}</div>
                        <div class="project-card-loc">📍 {location_str}</div>
                    </div>
                    <div class="project-price">{price_text}</div>
                </div>
                <div class="badge-row">{sales_badge} {const_badge}</div>
                <div class="inv-grid">
                    <div>
                        <div class="inv-cell-label">Property Type</div>
                        <div class="inv-cell-val">{ptype_str}</div>
                    </div>
                    <div>
                        <div class="inv-cell-label">Bedrooms</div>
                        <div class="inv-cell-val">{beds_str}</div>
                    </div>
                    <div>
                        <div class="inv-cell-label">Handover</div>
                        <div class="inv-cell-val">{handover_str}</div>
                    </div>
                    <div>
                        <div class="inv-cell-label">Payment Plan</div>
                        <div class="inv-cell-val">{plan_str}</div>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button(
        f"Open {project['name']} →",
        key=f"{key_prefix}_open_proj_{project['id']}",
        width="stretch",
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
    """Render the compact, inventory-style Main Dashboard."""
    render_hero(
        "DAMAC PROPERTIES  •  DUBAI PORTFOLIO",
        "DAMAC PROPERTY HUB",
        "Live project inventory, verified starting prices, unit configurations, payment plans, and brochures.",
    )

    metrics = get_dashboard_metrics()
    projects = get_all_projects()

    # Slim 6-card KPI Strip
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    kpis = [
        (c1, "Total Projects", str(metrics["total_projects"]), "Active portfolio"),
        (c2, "Off-Plan", str(metrics["off_plan_projects"]), "Active launches"),
        (c3, "Ready", str(metrics["ready_projects"]), "Move-in / Completed"),
        (c4, "Under Build", str(metrics["under_construction_projects"]), "Active construction"),
        (
            c5,
            "Avail. Units",
            str(metrics["total_available_units"]),
            "Verified inventory" if metrics["total_available_units"] > 0 else "Awaiting unit sheets",
        ),
        (c6, "Latest Update", projects[0]["name"] if projects else "None", (projects[0]["updated_at"][:10]) if projects else ""),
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

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

    # Compact Single-Row Inventory Filter Bar + Popover for Advanced Filters
    all_locations = sorted({p.get("community") or "Not verified" for p in projects})
    verified_prices = [
        float(p.get("starting_price") or p.get("min_config_price"))
        for p in projects
        if (p.get("starting_price") or p.get("min_config_price"))
    ]
    max_known_price = int(max(verified_prices)) if verified_prices else 10_000_000
    slider_max = max(max_known_price, 10_000_000)

    tb1, tb2, tb3, tb4, tb5 = st.columns([2.2, 1.3, 1.3, 1.1, 1.0])
    with tb1:
        search_q = st.text_input(
            "Search",
            placeholder="🔍 Search project, community, or type...",
            label_visibility="collapsed",
            key="dash_search",
        )
    with tb2:
        loc_f = st.multiselect("Community", options=all_locations, placeholder="Community", label_visibility="collapsed", key="dash_loc_filter")
    with tb3:
        ptype_f = st.multiselect("Property Type", options=PROPERTY_TYPE_OPTIONS, placeholder="Property Type", label_visibility="collapsed", key="dash_ptype_filter")
    with tb4:
        view_mode = st.selectbox("Layout", ["Inventory Grid", "Broker Table"], label_visibility="collapsed", key="dash_view_mode")
    with tb5:
        with st.popover("⚙️ Filters", width="stretch"):
            sales_f = st.multiselect("Sales Status", options=SALES_STATUS_OPTIONS, key="dash_sales_filter")
            const_f = st.multiselect("Construction Status", options=CONSTRUCTION_STATUS_OPTIONS, key="dash_const_filter")
            bed_f = st.multiselect("Bedrooms", options=BEDROOM_OPTIONS, key="dash_bed_filter")
            price_range = st.slider(
                "Starting Price (AED)",
                min_value=0,
                max_value=slider_max,
                value=(0, slider_max),
                step=50_000,
                format="AED %d",
                key="dash_price_slider",
            )
            include_unverified = st.checkbox("Include unverified prices", value=True, key="dash_include_unverified_price")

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

    hdr_l, hdr_r = st.columns([3.2, 1])
    with hdr_l:
        st.markdown(f"#### Project Inventory ({len(filtered)} of {len(projects)})")
    with hdr_r:
        if st.button("➕ Add New Project", width="stretch", key="dash_quick_add"):
            st.session_state["current_page"] = "Add New Project"
            st.rerun()

    if not filtered:
        st.info("No projects match your filters. Adjust search or reset filters inside ⚙️ Filters.")
        return

    if view_mode == "Broker Table":
        inv_rows = [
            {
                "Project": p["name"],
                "Community": display_or_unverified(p.get("community")),
                "Type": display_or_unverified(p.get("project_type")),
                "Bedrooms": display_or_unverified(p.get("bedroom_list")),
                "Starting Price": format_aed(p.get("starting_price") or p.get("min_config_price")),
                "Payment Plan": display_or_unverified(p.get("primary_payment_plan")),
                "Handover": display_or_unverified(p.get("expected_handover_date")),
                "Sales Status": p.get("sales_status"),
                "Construction": p.get("construction_status"),
                "Amenities": p.get("amenity_count", 0),
                "Verified": display_or_unverified(p.get("info_last_verified")),
            }
            for p in filtered
        ]
        st.dataframe(pd.DataFrame(inv_rows), width="stretch", hide_index=True)

        # Quick-open bar for table rows
        q1, q2 = st.columns([2.5, 1])
        with q1:
            sel_pid = st.selectbox(
                "Quick Open Project Profile",
                options=[p["id"] for p in filtered],
                format_func=lambda pid: next(x["name"] for x in filtered if x["id"] == pid),
                label_visibility="collapsed",
                key="dash_table_open_sel",
            )
        with q2:
            if st.button("Open Selected Profile →", type="primary", width="stretch", key="dash_table_open_btn"):
                open_project_profile(sel_pid)
    else:
        for i in range(0, len(filtered), 2):
            cols = st.columns(2, gap="medium")
            for idx, col in enumerate(cols):
                if i + idx < len(filtered):
                    with col:
                        render_project_card(filtered[i + idx], key_prefix="dash", show_image=True)
