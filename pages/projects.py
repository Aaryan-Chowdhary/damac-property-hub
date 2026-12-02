"""All Projects directory and Complete Project Profile page (Sections A–H)."""

from __future__ import annotations

import os
from typing import Any, Dict, List

import pandas as pd
import streamlit as st

from database import (
    AMENITY_CATEGORIES,
    BEDROOM_OPTIONS,
    CONFIG_AVAILABILITY_OPTIONS,
    CONSTRUCTION_STATUS_OPTIONS,
    DOCUMENT_CATEGORIES,
    PROPERTY_TYPE_OPTIONS,
    SALES_STATUS_OPTIONS,
    add_project_note,
    add_research_source,
    add_unit_configuration,
    create_or_get_amenity,
    delete_document,
    delete_payment_plan,
    delete_project,
    delete_project_note,
    delete_research_source,
    delete_unit_configuration,
    get_all_amenities,
    get_all_projects,
    get_payment_plans,
    get_project_amenities,
    get_project_by_id,
    get_project_documents,
    get_project_notes,
    get_research_sources,
    get_unit_configurations,
    link_amenity_to_project,
    save_payment_plan,
    save_project_image,
    save_uploaded_document,
    set_project_amenities,
    today_iso,
    update_project,
    update_unit_configuration,
)
from pages.dashboard import filter_projects, render_project_card
from utils.helpers import (
    display_or_unverified,
    format_aed,
    format_sqft_range,
    render_document_preview,
    resolve_upload_path,
    validate_payment_plan,
)
from utils.research import (
    extract_project_fields_from_text,
    extract_text_from_pdf_bytes,
    fetch_url_content,
    search_public_web,
)
from utils.styles import make_badge_html, render_hero


def render_all_projects() -> None:
    """Render the All Projects catalog with filters and quick table/card toggle."""
    render_hero(
        "PORTFOLIO DIRECTORY",
        "ALL DAMAC PROJECTS",
        "Browse, filter, and open complete profiles for all tracked DAMAC Properties developments.",
    )

    projects = get_all_projects()
    if not projects:
        st.info("No projects in database yet. Use 'Add New Project' to create one.")
        return

    c1, c2, c3, c4, c5 = st.columns([2.0, 1.2, 1.2, 1.0, 1.0])
    with c1:
        q = st.text_input("Search", placeholder="🔍 Search project, community, type...", label_visibility="collapsed", key="all_proj_q")
    with c2:
        loc_f = st.multiselect("Community", sorted({p.get("community") or "Not verified" for p in projects}), placeholder="Community", label_visibility="collapsed", key="all_proj_loc")
    with c3:
        ptype_f = st.multiselect("Property Type", PROPERTY_TYPE_OPTIONS, placeholder="Property Type", label_visibility="collapsed", key="all_proj_ptype")
    with c4:
        view_mode = st.selectbox("View", ["Table", "Cards"], label_visibility="collapsed", key="all_proj_view")
    with c5:
        with st.popover("⚙️ Filters", width="stretch"):
            sales_f = st.multiselect("Sales Status", SALES_STATUS_OPTIONS, key="all_proj_sales")
            const_f = st.multiselect("Construction Status", CONSTRUCTION_STATUS_OPTIONS, key="all_proj_const")
            bed_f = st.multiselect("Bedrooms", BEDROOM_OPTIONS, key="all_proj_bed")

    filtered = filter_projects(
        projects,
        search_query=q,
        sales_filter=sales_f,
        construction_filter=const_f,
        location_filter=loc_f,
        property_type_filter=ptype_f,
        bedroom_filter=bed_f,
        price_range=(0, 500_000_000),
        include_unverified_price=True,
    )

    st.caption(f"Showing {len(filtered)} of {len(projects)} projects")

    if not filtered:
        st.info("No projects match your current filters.")
        return

    if view_mode == "Table":
        rows = [
            {
                "Project": p["name"],
                "Community": display_or_unverified(p.get("community")),
                "Property Type": display_or_unverified(p.get("project_type")),
                "Bedrooms": display_or_unverified(p.get("bedroom_list")),
                "Starting Price": format_aed(p.get("starting_price")),
                "Payment Plan": display_or_unverified(p.get("primary_payment_plan")),
                "Handover": display_or_unverified(p.get("expected_handover_date")),
                "Sales Status": p.get("sales_status"),
                "Construction": p.get("construction_status"),
                "Amenities": p.get("amenity_count", 0),
                "Last Verified": display_or_unverified(p.get("info_last_verified")),
            }
            for p in filtered
        ]
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

        sel_cols = st.columns([2.5, 1])
        with sel_cols[0]:
            proj_choice = st.selectbox(
                "Select a project to open its complete profile",
                options=[p["id"] for p in filtered],
                format_func=lambda pid: next((x["name"] for x in filtered if x["id"] == pid), str(pid)),
                label_visibility="collapsed",
                key="all_proj_table_select",
            )
        with sel_cols[1]:
            if st.button("Open Complete Profile →", type="primary", width="stretch", key="all_proj_table_btn"):
                st.session_state["selected_project_id"] = proj_choice
                st.session_state["current_page"] = "Project Profile"
                st.rerun()
    else:
        for i in range(0, len(filtered), 2):
            cols = st.columns(2, gap="medium")
            for idx, col in enumerate(cols):
                if i + idx < len(filtered):
                    with col:
                        render_project_card(filtered[i + idx], key_prefix="allproj")


def render_project_profile() -> None:
    """Render the dedicated Complete Project Profile page with Sections A–H."""
    all_projects = get_all_projects()
    if not all_projects:
        st.warning("No projects exist in the database yet.")
        return

    selected_id = st.session_state.get("selected_project_id")
    if not selected_id or not any(p["id"] == selected_id for p in all_projects):
        selected_id = all_projects[0]["id"]
        st.session_state["selected_project_id"] = selected_id

    # Navigation bar & project switcher
    nav1, nav2, nav3 = st.columns([1.2, 2.5, 1.3])
    with nav1:
        if st.button("← Back to Dashboard", width="stretch", key="prof_back_dash"):
            st.session_state["current_page"] = "Dashboard"
            st.rerun()
    with nav2:
        chosen_id = st.selectbox(
            "Switch Project",
            options=[p["id"] for p in all_projects],
            index=[p["id"] for p in all_projects].index(selected_id),
            format_func=lambda pid: next((x["name"] for x in all_projects if x["id"] == pid), str(pid)),
            label_visibility="collapsed",
            key="prof_switcher",
        )
        if chosen_id != selected_id:
            st.session_state["selected_project_id"] = chosen_id
            st.rerun()
    with nav3:
        if st.button("All Projects Directory", width="stretch", key="prof_back_all"):
            st.session_state["current_page"] = "All Projects"
            st.rerun()

    project = get_project_by_id(selected_id)
    if not project:
        st.error("Project record not found.")
        return

    # Profile Top Summary Card
    top_l, top_r = st.columns([1.15, 2.2], gap="large")
    with top_l:
        resolved_img = resolve_upload_path(project.get("image_path"))
        if resolved_img is not None:
            st.image(str(resolved_img), width="stretch")
        else:
            st.info("No cover photo uploaded yet.")
        with st.expander("📷 Cover Photo"):
            new_photo = st.file_uploader(
                "Upload project image (PNG/JPG/WEBP)",
                type=["png", "jpg", "jpeg", "webp"],
                key=f"cover_upload_{project['id']}",
            )
            if new_photo is not None:
                if st.button("Save Cover Photo", type="primary", key=f"save_cover_{project['id']}"):
                    save_project_image(project["id"], new_photo.name, new_photo.getvalue())
                    st.success("Project cover photo updated and saved to disk & SQLite.")
                    st.rerun()

    with top_r:
        sales_badge = make_badge_html(project.get("sales_status") or "Sales status unverified")
        const_badge = make_badge_html(project.get("construction_status") or "Construction status unverified")
        price_str = format_aed(project.get("starting_price"), fallback="Starting Price: Not verified")
        if price_str != "Starting Price: Not verified":
            price_str = f"Published Starting Price: {price_str}"

        st.markdown(
            f"""
            <div class="hub-hero" style="margin-bottom:0.6rem;">
                <div class="hub-eyebrow">{display_or_unverified(project.get('developer'), 'DAMAC Properties')}  •  {display_or_unverified(project.get('property_category'))}</div>
                <h1 class="hub-title">{project['name']}</h1>
                <div class="hub-subtitle">📍 {display_or_unverified(project.get('exact_location'))}</div>
                <div class="badge-row" style="margin-top:0.55rem;">{sales_badge} {const_badge}</div>
                <div class="project-price" style="margin-top:0.45rem;">{price_str}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if project.get("starting_price_note"):
            st.caption(f"ℹ️ {project['starting_price_note']}")

    # Full-width 4-card metadata strip so values never truncate
    pm1, pm2, pm3, pm4 = st.columns(4)
    meta_cards = [
        (pm1, "Community", display_or_unverified(project.get("community"))),
        (pm2, "Expected Handover", display_or_unverified(project.get("expected_handover_date"))),
        (pm3, "Last Verified", display_or_unverified(project.get("info_last_verified"))),
        (pm4, "Last Updated", (project.get("updated_at") or "")[:10] or "Not verified"),
    ]
    for col, lbl, val in meta_cards:
        with col:
            st.markdown(
                f"""
                <div class="kpi-card" style="min-height:64px; margin-bottom:0.65rem;">
                    <div class="kpi-label">{lbl}</div>
                    <div class="kpi-value" style="font-size:0.98rem;" title="{val}">{val}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Eight Sections (A–H) in Clean Tabs
    tabs = st.tabs(
        [
            "A. Overview",
            "B. Status",
            "C. Pricing & Units",
            "D. Payment Plan",
            "E. Amenities",
            "F. Location",
            "G. Documents",
            "H. Notes & Sources",
        ]
    )

    # ------------------------------------------------------------------
    # SECTION A: GENERAL OVERVIEW
    # ------------------------------------------------------------------
    with tabs[0]:
        st.markdown('<div class="section-heading">Section A: General Overview</div>', unsafe_allow_html=True)
        with st.form(f"form_sec_a_{project['id']}"):
            a1, a2 = st.columns(2)
            with a1:
                name_val = st.text_input("Project Name *", value=project.get("name") or "")
                dev_val = st.text_input("Developer", value=project.get("developer") or "DAMAC Properties")
                comm_val = st.text_input("Community", value=project.get("community") or "")
                loc_val = st.text_input("Exact Location", value=project.get("exact_location") or "")
                maps_val = st.text_input("Google Maps Link", value=project.get("google_maps_url") or "")
            with a2:
                cat_val = st.text_input("Property Category", value=project.get("property_category") or "")
                ptype_val = st.text_input("Project Type", value=project.get("project_type") or "")
                launch_val = st.text_input(
                    "Project Launch Date",
                    value=project.get("project_launch_date") or "",
                    placeholder="Leave blank if Not verified",
                )
                sales_launch_val = st.text_input(
                    "Sales Launch Date",
                    value=project.get("sales_launch_date") or "",
                    placeholder="Leave blank if Not verified",
                )
                cluster_val = st.text_input("Building or Cluster Information", value=project.get("building_cluster_info") or "")

            desc_val = st.text_area("Project Description", value=project.get("description") or "", height=110)

            sp_col1, sp_col2 = st.columns([1, 2])
            with sp_col1:
                cur_sp = float(project.get("starting_price") or 0)
                start_price_val = st.number_input(
                    "Published Starting Price (AED, 0 = Not verified)",
                    min_value=0.0,
                    value=cur_sp,
                    step=10000.0,
                )
            with sp_col2:
                sp_note_val = st.text_input(
                    "Starting Price Note / Clarification",
                    value=project.get("starting_price_note") or "",
                    placeholder="e.g., Published starting price (live unit availability unverified)",
                )

            save_a = st.form_submit_button("💾 Save General Overview", type="primary")
            if save_a:
                if not name_val.strip():
                    st.error("Project name is required.")
                else:
                    try:
                        update_project(
                            project["id"],
                            {
                                "name": name_val.strip(),
                                "slug": name_val.strip().lower().replace(" ", "-"),
                                "developer": dev_val.strip() or "DAMAC Properties",
                                "community": comm_val.strip(),
                                "exact_location": loc_val.strip(),
                                "google_maps_url": maps_val.strip(),
                                "property_category": cat_val.strip(),
                                "project_type": ptype_val.strip(),
                                "project_launch_date": launch_val.strip(),
                                "sales_launch_date": sales_launch_val.strip(),
                                "building_cluster_info": cluster_val.strip(),
                                "description": desc_val.strip(),
                                "starting_price": start_price_val if start_price_val > 0 else None,
                                "starting_price_note": sp_note_val.strip(),
                            },
                            price_change_note="Updated via Section A General Overview",
                        )
                        st.success("General Overview saved to SQLite.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not save changes: {exc}")

        if project.get("google_maps_url"):
            st.link_button("🗺️ Open Project in Google Maps", project["google_maps_url"])

    # ------------------------------------------------------------------
    # SECTION B: PROJECT STATUS
    # ------------------------------------------------------------------
    with tabs[1]:
        st.markdown('<div class="section-heading">Section B: Project Status (Sales & Construction Separate)</div>', unsafe_allow_html=True)
        with st.form(f"form_sec_b_{project['id']}"):
            b1, b2 = st.columns(2)
            with b1:
                sales_idx = (
                    SALES_STATUS_OPTIONS.index(project["sales_status"])
                    if project.get("sales_status") in SALES_STATUS_OPTIONS
                    else SALES_STATUS_OPTIONS.index("Sales status unverified")
                )
                sales_status_val = st.selectbox("Sales Status", options=SALES_STATUS_OPTIONS, index=sales_idx)
                exp_ho_val = st.text_input(
                    "Expected Handover Date",
                    value=project.get("expected_handover_date") or "",
                    placeholder="e.g., Q4 2029 (leave blank if unverified)",
                )
                status_ver_val = st.text_input(
                    "Last Status Verification Date",
                    value=project.get("status_last_verified") or today_iso(),
                )

            with b2:
                const_idx = (
                    CONSTRUCTION_STATUS_OPTIONS.index(project["construction_status"])
                    if project.get("construction_status") in CONSTRUCTION_STATUS_OPTIONS
                    else CONSTRUCTION_STATUS_OPTIONS.index("Construction status unverified")
                )
                const_status_val = st.selectbox(
                    "Construction Status", options=CONSTRUCTION_STATUS_OPTIONS, index=const_idx
                )
                act_ho_val = st.text_input(
                    "Actual Handover Date",
                    value=project.get("actual_handover_date") or "",
                    placeholder="Leave blank if Not verified / not handed over",
                )
                prog_known = project.get("construction_progress") is not None
                has_prog = st.checkbox("Construction progress % is verified", value=prog_known)
                prog_val = st.slider(
                    "Construction Progress (%)",
                    min_value=0,
                    max_value=100,
                    value=int(project.get("construction_progress") or 0),
                )

            if st.form_submit_button("💾 Save Project Status", type="primary"):
                update_project(
                    project["id"],
                    {
                        "sales_status": sales_status_val,
                        "construction_status": const_status_val,
                        "expected_handover_date": exp_ho_val.strip(),
                        "actual_handover_date": act_ho_val.strip(),
                        "construction_progress": float(prog_val) if has_prog else None,
                        "status_last_verified": status_ver_val.strip(),
                    },
                )
                st.success("Project sales & construction status saved.")
                st.rerun()

    # ------------------------------------------------------------------
    # SECTION C: PRICING AND UNIT CONFIGURATION
    # ------------------------------------------------------------------
    with tabs[2]:
        st.markdown('<div class="section-heading">Section C: Pricing & Unit Configurations</div>', unsafe_allow_html=True)
        st.caption(
            "Published unit configurations and starting prices are distinct from live unit inventory. "
            "Updating any configuration's starting price automatically records an entry in Price History."
        )
        configs = get_unit_configurations(project["id"])
        if configs:
            cfg_table = [
                {
                    "ID": c["id"],
                    "Unit Type": c["unit_type"],
                    "Bedrooms": c["bedrooms"],
                    "Property Type": c["property_type"],
                    "Area (sq. ft.)": format_sqft_range(c.get("min_area_sqft"), c.get("max_area_sqft")),
                    "Starting Price": format_aed(c.get("starting_price_aed")),
                    "Max Price": format_aed(c.get("max_price_aed")),
                    "Price / sq. ft.": f"AED {c['price_per_sqft']:,.0f}" if c.get("price_per_sqft") else "Not verified",
                    "Availability": c.get("availability") or "Unverified",
                    "Avail. Units": c["available_units_count"] if c.get("available_units_count") is not None else "Not verified",
                    "Verified": display_or_unverified(c.get("last_verified")),
                }
                for c in configs
            ]
            st.dataframe(pd.DataFrame(cfg_table), width="stretch", hide_index=True)

            with st.expander("✏️ Edit or Delete an Existing Unit Configuration"):
                selected_cfg_id = st.selectbox(
                    "Choose configuration",
                    options=[c["id"] for c in configs],
                    format_func=lambda cid: next(
                        f"{x['unit_type']} ({x['bedrooms']} {x['property_type']})"
                        for x in configs
                        if x["id"] == cid
                    ),
                    key=f"edit_cfg_sel_{project['id']}",
                )
                target_cfg = next(x for x in configs if x["id"] == selected_cfg_id)
                with st.form(f"edit_cfg_form_{selected_cfg_id}"):
                    ec1, ec2, ec3 = st.columns(3)
                    with ec1:
                        u_type = st.text_input("Unit Type", value=target_cfg["unit_type"])
                        u_bed = st.selectbox(
                            "Bedrooms",
                            BEDROOM_OPTIONS,
                            index=BEDROOM_OPTIONS.index(target_cfg["bedrooms"]) if target_cfg["bedrooms"] in BEDROOM_OPTIONS else 0,
                        )
                        u_ptype = st.selectbox(
                            "Property Type",
                            PROPERTY_TYPE_OPTIONS,
                            index=PROPERTY_TYPE_OPTIONS.index(target_cfg["property_type"])
                            if target_cfg["property_type"] in PROPERTY_TYPE_OPTIONS
                            else 0,
                        )
                    with ec2:
                        u_min_a = st.number_input("Min Area (sq. ft.)", min_value=0.0, value=float(target_cfg.get("min_area_sqft") or 0), step=10.0)
                        u_max_a = st.number_input("Max Area (sq. ft.)", min_value=0.0, value=float(target_cfg.get("max_area_sqft") or 0), step=10.0)
                        u_avail = st.selectbox(
                            "Availability",
                            CONFIG_AVAILABILITY_OPTIONS,
                            index=CONFIG_AVAILABILITY_OPTIONS.index(target_cfg["availability"])
                            if target_cfg.get("availability") in CONFIG_AVAILABILITY_OPTIONS
                            else 3,
                        )
                    with ec3:
                        u_sp = st.number_input("Starting Price (AED, 0 = Not verified)", min_value=0.0, value=float(target_cfg.get("starting_price_aed") or 0), step=10000.0)
                        u_mp = st.number_input("Max Price (AED, 0 = Not verified)", min_value=0.0, value=float(target_cfg.get("max_price_aed") or 0), step=10000.0)
                        u_cnt = st.number_input("Available Units Count (-1 = Not verified)", min_value=-1, value=int(target_cfg["available_units_count"]) if target_cfg.get("available_units_count") is not None else -1, step=1)

                    u_src = st.text_input("Source URL", value=target_cfg.get("source_url") or "")
                    u_note = st.text_input("Price Update Note (logged if price changes)", value="Updated unit configuration pricing")

                    b_save, b_del = st.columns([2, 1])
                    with b_save:
                        do_update_cfg = st.form_submit_button("💾 Update Configuration", type="primary")
                    with b_del:
                        do_delete_cfg = st.form_submit_button("🗑️ Delete Configuration")

                    if do_update_cfg:
                        update_unit_configuration(
                            selected_cfg_id,
                            {
                                "unit_type": u_type.strip(),
                                "bedrooms": u_bed,
                                "property_type": u_ptype,
                                "min_area_sqft": u_min_a if u_min_a > 0 else None,
                                "max_area_sqft": u_max_a if u_max_a > 0 else None,
                                "starting_price_aed": u_sp if u_sp > 0 else None,
                                "max_price_aed": u_mp if u_mp > 0 else None,
                                "availability": u_avail,
                                "available_units_count": int(u_cnt) if u_cnt >= 0 else None,
                                "source_url": u_src.strip(),
                                "last_verified": today_iso(),
                            },
                            price_note=u_note.strip() or "Updated unit configuration price",
                        )
                        st.success("Unit configuration updated (price change logged if applicable).")
                        st.rerun()

                    if do_delete_cfg:
                        delete_unit_configuration(selected_cfg_id)
                        st.success("Unit configuration deleted.")
                        st.rerun()
        else:
            st.info("No unit configurations added for this project yet.")

        with st.expander("➕ Add New Unit Configuration", expanded=not bool(configs)):
            with st.form(f"add_cfg_form_{project['id']}"):
                nc1, nc2, nc3 = st.columns(3)
                with nc1:
                    new_utype = st.text_input("Unit Type Label *", placeholder="e.g., 2BR Golf View Apartment")
                    new_bed = st.selectbox("Bedrooms", BEDROOM_OPTIONS, index=2)
                    new_ptype = st.selectbox("Property Type", PROPERTY_TYPE_OPTIONS, index=0)
                with nc2:
                    new_min_a = st.number_input("Min Area (sq. ft.)", min_value=0.0, value=0.0, step=10.0)
                    new_max_a = st.number_input("Max Area (sq. ft.)", min_value=0.0, value=0.0, step=10.0)
                    new_avail = st.selectbox("Availability", CONFIG_AVAILABILITY_OPTIONS, index=3)
                with nc3:
                    new_sp = st.number_input("Starting Price (AED, 0 = Not verified)", min_value=0.0, value=0.0, step=10000.0)
                    new_mp = st.number_input("Max Price (AED, 0 = Not verified)", min_value=0.0, value=0.0, step=10000.0)
                    new_cnt = st.number_input("Available Units Count (-1 = Not verified)", min_value=-1, value=-1, step=1)

                new_src = st.text_input("Source URL", placeholder="https://www.damacproperties.com/...")
                if st.form_submit_button("➕ Add Configuration", type="primary"):
                    if not new_utype.strip():
                        st.error("Please provide a Unit Type label.")
                    else:
                        add_unit_configuration(
                            project["id"],
                            {
                                "unit_type": new_utype.strip(),
                                "bedrooms": new_bed,
                                "property_type": new_ptype,
                                "min_area_sqft": new_min_a if new_min_a > 0 else None,
                                "max_area_sqft": new_max_a if new_max_a > 0 else None,
                                "starting_price_aed": new_sp if new_sp > 0 else None,
                                "max_price_aed": new_mp if new_mp > 0 else None,
                                "availability": new_avail,
                                "available_units_count": int(new_cnt) if new_cnt >= 0 else None,
                                "source_url": new_src.strip(),
                                "last_verified": today_iso(),
                            },
                        )
                        st.success("Unit configuration added and saved to SQLite.")
                        st.rerun()

    # ------------------------------------------------------------------
    # SECTION D: PAYMENT PLAN
    # ------------------------------------------------------------------
    with tabs[3]:
        st.markdown('<div class="section-heading">Section D: Payment Plan & 100% Validation</div>', unsafe_allow_html=True)
        plans = get_payment_plans(project["id"])
        for plan in plans:
            total, is_valid, msg = validate_payment_plan(
                plan["booking_pct"],
                plan["during_construction_pct"],
                plan["on_handover_pct"],
                plan["post_handover_pct"],
            )
            with st.expander(f"💳 {plan['plan_name']} (Total: {total:.0f}%)", expanded=True):
                if is_valid:
                    st.success(msg)
                else:
                    st.warning(msg)

                with st.form(f"edit_pp_{plan['id']}"):
                    pp_name = st.text_input("Plan Name", value=plan["plan_name"])
                    pc1, pc2, pc3, pc4 = st.columns(4)
                    bk = pc1.number_input("Booking (%)", min_value=0.0, max_value=100.0, value=float(plan["booking_pct"]), step=1.0)
                    dc = pc2.number_input("During Construction (%)", min_value=0.0, max_value=100.0, value=float(plan["during_construction_pct"]), step=1.0)
                    ho = pc3.number_input("On Handover (%)", min_value=0.0, max_value=100.0, value=float(plan["on_handover_pct"]), step=1.0)
                    po = pc4.number_input("Post-Handover (%)", min_value=0.0, max_value=100.0, value=float(plan["post_handover_pct"]), step=1.0)

                    pp_desc = st.text_area("Payment Plan Description", value=plan.get("description") or "", height=80)
                    pp_src = st.text_input("Source URL", value=plan.get("source_url") or "")
                    pp_ver = st.checkbox("Payment plan verified from official source", value=bool(plan.get("is_verified")))

                    st.markdown("**Individual Instalment Dates & Milestones**")
                    inst_df = pd.DataFrame(
                        plan.get("installments")
                        or [{"milestone": "Booking Deposit", "percentage": bk, "due_date": "On Booking"}]
                    )
                    edited_inst = st.data_editor(
                        inst_df,
                        num_rows="dynamic",
                        width="stretch",
                        key=f"inst_editor_{plan['id']}",
                    )

                    s_col, d_col = st.columns([2, 1])
                    save_pp_btn = s_col.form_submit_button("💾 Save Payment Plan", type="primary")
                    del_pp_btn = d_col.form_submit_button("🗑️ Delete Plan")

                    if save_pp_btn:
                        _, valid_now, val_msg = validate_payment_plan(bk, dc, ho, po)
                        records = [
                            {
                                "milestone": str(r.get("milestone") or ""),
                                "percentage": float(r.get("percentage") or 0),
                                "due_date": str(r.get("due_date") or ""),
                            }
                            for r in edited_inst.to_dict("records")
                            if str(r.get("milestone") or "").strip()
                        ]
                        save_payment_plan(
                            project["id"],
                            {
                                "plan_name": pp_name.strip(),
                                "booking_pct": bk,
                                "during_construction_pct": dc,
                                "on_handover_pct": ho,
                                "post_handover_pct": po,
                                "installments": records,
                                "description": pp_desc.strip(),
                                "is_verified": pp_ver,
                                "source_url": pp_src.strip(),
                            },
                            plan_id=plan["id"],
                        )
                        if valid_now:
                            st.success("Payment plan saved (100% validated).")
                        else:
                            st.warning(f"Payment plan saved, but check percentages: {val_msg}")
                        st.rerun()

                    if del_pp_btn:
                        delete_payment_plan(plan["id"])
                        st.success("Payment plan deleted.")
                        st.rerun()

        with st.expander("➕ Add Another Payment Plan", expanded=not bool(plans)):
            with st.form(f"add_pp_{project['id']}"):
                np_name = st.text_input("Plan Name", value="New Payment Plan")
                npc1, npc2, npc3, npc4 = st.columns(4)
                nbk = npc1.number_input("Booking (%)", 0.0, 100.0, 20.0, 1.0)
                ndc = npc2.number_input("During Construction (%)", 0.0, 100.0, 40.0, 1.0)
                nho = npc3.number_input("On Handover (%)", 0.0, 100.0, 40.0, 1.0)
                npo = npc4.number_input("Post-Handover (%)", 0.0, 100.0, 0.0, 1.0)
                np_desc = st.text_area("Description", placeholder="Outline installment schedule...")
                np_src = st.text_input("Source URL")
                np_ver = st.checkbox("Verified from source", value=False)
                if st.form_submit_button("➕ Save New Payment Plan", type="primary"):
                    _, valid_now, val_msg = validate_payment_plan(nbk, ndc, nho, npo)
                    save_payment_plan(
                        project["id"],
                        {
                            "plan_name": np_name.strip(),
                            "booking_pct": nbk,
                            "during_construction_pct": ndc,
                            "on_handover_pct": nho,
                            "post_handover_pct": npo,
                            "installments": [
                                {"milestone": "Booking", "percentage": nbk, "due_date": "On Booking"},
                                {"milestone": "During Construction", "percentage": ndc, "due_date": "Construction Milestones"},
                                {"milestone": "On Handover", "percentage": nho, "due_date": "Completion"},
                            ],
                            "description": np_desc.strip(),
                            "is_verified": np_ver,
                            "source_url": np_src.strip(),
                        },
                    )
                    if valid_now:
                        st.success("New payment plan added (totals 100%).")
                    else:
                        st.warning(f"New payment plan saved with warning: {val_msg}")
                    st.rerun()

    # ------------------------------------------------------------------
    # SECTION E: AMENITIES
    # ------------------------------------------------------------------
    with tabs[4]:
        st.markdown('<div class="section-heading">Section E: Project Amenities</div>', unsafe_allow_html=True)
        all_amenities = get_all_amenities()
        proj_amenities = get_project_amenities(project["id"])
        linked_ids = {a["id"] for a in proj_amenities}

        if proj_amenities:
            grouped: Dict[str, List[str]] = {}
            for a in proj_amenities:
                grouped.setdefault(a["category"], []).append(a["name"])
            for cat, names in grouped.items():
                badges = " ".join(make_badge_html(n, "badge-gold") for n in names)
                st.markdown(f"**{cat}:** {badges}", unsafe_allow_html=True)
        else:
            st.info("No amenities linked to this project yet.")

        st.divider()
        am_col1, am_col2 = st.columns([1.4, 1], gap="large")
        with am_col1:
            with st.form(f"link_amenities_{project['id']}"):
                amenity_map = {a["id"]: f"[{a['category']}] {a['name']}" for a in all_amenities}
                selected_aids = st.multiselect(
                    "Select Amenities from Directory",
                    options=list(amenity_map.keys()),
                    default=[aid for aid in amenity_map if aid in linked_ids],
                    format_func=lambda aid: amenity_map[aid],
                )
                if st.form_submit_button("💾 Update Project Amenities", type="primary"):
                    set_project_amenities(project["id"], selected_aids)
                    st.success("Project amenities updated.")
                    st.rerun()

        with am_col2:
            with st.form(f"custom_amenity_{project['id']}"):
                st.markdown("**Add Custom Amenity**")
                ca_name = st.text_input("Amenity Name", placeholder="e.g., Sky Infinity Pool")
                ca_cat = st.selectbox("Category", AMENITY_CATEGORIES)
                ca_desc = st.text_input("Short Description (optional)")
                if st.form_submit_button("➕ Create & Link Amenity"):
                    if not ca_name.strip():
                        st.error("Amenity name is required.")
                    else:
                        aid = create_or_get_amenity(ca_name.strip(), ca_cat, ca_desc.strip(), is_custom=True)
                        link_amenity_to_project(project["id"], aid)
                        st.success(f"Added and linked '{ca_name.strip()}'.")
                        st.rerun()

    # ------------------------------------------------------------------
    # SECTION F: LOCATION AND CONNECTIVITY
    # ------------------------------------------------------------------
    with tabs[5]:
        st.markdown('<div class="section-heading">Section F: Location & Connectivity</div>', unsafe_allow_html=True)
        st.caption("Unverified distances or travel times remain blank and are treated as 'Not verified'.")

        with st.form(f"form_sec_f_{project['id']}"):
            f1, f2 = st.columns(2)
            with f1:
                f_addr = st.text_input("Full Project Address", value=project.get("full_address") or "")
                f_comm = st.text_input("Community", value=project.get("community") or "")
                f_maps = st.text_input("Google Maps URL", value=project.get("google_maps_url") or "")
                f_metro = st.text_input("Nearby Metro Stations", value=project.get("nearby_metro") or "", placeholder="Not verified")
                f_malls = st.text_input("Nearby Malls", value=project.get("nearby_malls") or "", placeholder="Not verified")
            with f2:
                f_schools = st.text_input("Nearby Schools", value=project.get("nearby_schools") or "", placeholder="Not verified")
                f_hosp = st.text_input("Hospitals", value=project.get("nearby_hospitals") or "", placeholder="Not verified")
                f_air = st.text_input("Airports", value=project.get("nearby_airports") or "", placeholder="Not verified")
                f_roads = st.text_input("Major Roads", value=project.get("major_roads") or "", placeholder="Not verified")
            f_times = st.text_area(
                "Approximate Travel Times (verified only)",
                value=project.get("travel_times") or "",
                height=130,
                placeholder="Enter only verified travel times...",
            )

            if st.form_submit_button("💾 Save Location & Connectivity", type="primary"):
                update_project(
                    project["id"],
                    {
                        "full_address": f_addr.strip(),
                        "community": f_comm.strip(),
                        "google_maps_url": f_maps.strip(),
                        "nearby_metro": f_metro.strip(),
                        "nearby_malls": f_malls.strip(),
                        "nearby_schools": f_schools.strip(),
                        "nearby_hospitals": f_hosp.strip(),
                        "nearby_airports": f_air.strip(),
                        "major_roads": f_roads.strip(),
                        "travel_times": f_times.strip(),
                    },
                )
                st.success("Location & connectivity details saved.")
                st.rerun()

    # ------------------------------------------------------------------
    # SECTION G: DOCUMENTS
    # ------------------------------------------------------------------
    with tabs[6]:
        st.markdown('<div class="section-heading">Section G: Project Documents & Brochures</div>', unsafe_allow_html=True)
        with st.form(f"upload_doc_{project['id']}"):
            d1, d2 = st.columns(2)
            with d1:
                doc_title = st.text_input("Document Title *", placeholder="e.g., Official Brochure 2026")
                doc_cat = st.selectbox("Category", DOCUMENT_CATEGORIES)
            with d2:
                doc_file = st.file_uploader(
                    "Choose PDF, Image, Excel or CSV",
                    type=["pdf", "png", "jpg", "jpeg", "webp", "xlsx", "csv"],
                )
                doc_notes = st.text_input("Notes (optional)")
            if st.form_submit_button("📤 Upload Document", type="primary"):
                if doc_file is None:
                    st.error("Please select a file to upload.")
                else:
                    save_uploaded_document(
                        project["id"],
                        doc_title.strip() or doc_file.name,
                        doc_cat,
                        doc_file.name,
                        doc_file.getvalue(),
                        file_type=doc_file.type or "",
                        notes=doc_notes.strip(),
                    )
                    st.success(f"Uploaded '{doc_file.name}' to {doc_cat}.")
                    st.rerun()

        docs = get_project_documents(project["id"])
        if docs:
            for doc in docs:
                with st.expander(f"📄 [{doc['category']}] {doc['title']} ({doc['file_name']})"):
                    st.caption(f"Uploaded: {doc['uploaded_at']}  •  Size: {(doc.get('file_size_bytes') or 0) / 1024:.1f} KB")
                    if doc.get("notes"):
                        st.write(doc["notes"])
                    render_document_preview(doc)
                    if st.button("🗑️ Delete Document", key=f"del_doc_prof_{doc['id']}"):
                        delete_document(doc["id"])
                        st.success("Document deleted.")
                        st.rerun()
        else:
            st.info("No documents uploaded for this project yet.")

    # ------------------------------------------------------------------
    # SECTION H: NOTES, SOURCES & ONLINE VERIFICATION
    # ------------------------------------------------------------------
    with tabs[7]:
        st.markdown('<div class="section-heading">Section H: Notes, Research Sources & Verification</div>', unsafe_allow_html=True)
        n_col, s_col = st.columns(2, gap="large")

        with n_col:
            st.markdown("#### Internal Notes & Sales Remarks")
            with st.form(f"add_note_{project['id']}"):
                ntype = st.selectbox("Note Type", ["Internal Note", "Sales Remark", "Verification Log"])
                ncontent = st.text_area("Content", height=90, placeholder="Enter private notes or sales talking points...")
                if st.form_submit_button("➕ Save Note", type="primary"):
                    if not ncontent.strip():
                        st.error("Note content cannot be empty.")
                    else:
                        add_project_note(project["id"], ntype, ncontent.strip())
                        st.success("Note saved.")
                        st.rerun()

            notes = get_project_notes(project["id"])
            for note in notes:
                with st.container(border=True):
                    st.caption(f"**{note['note_type']}** • {note['created_at']}")
                    st.write(note["content"])
                    if st.button("Delete Note", key=f"del_note_{note['id']}"):
                        delete_project_note(note["id"])
                        st.rerun()

        with s_col:
            st.markdown("#### Research Source URLs & Verification Dates")
            with st.form(f"add_src_{project['id']}"):
                sname = st.text_input("Source Name *", placeholder="e.g., DAMAC Official Brochure")
                surl = st.text_input("Source URL *", placeholder="https://www.damacproperties.com/...")
                scov = st.text_input("Fields Verified", placeholder="e.g., Prices, Handover, Payment Plan")
                sdate = st.text_input("Verified Date", value=today_iso())
                if st.form_submit_button("➕ Add Research Source", type="primary"):
                    if not sname.strip() or not surl.strip():
                        st.error("Source Name and URL are required.")
                    else:
                        add_research_source(project["id"], sname, surl, scov, sdate)
                        update_project(project["id"], {"info_last_verified": sdate.strip()})
                        st.success("Research source saved.")
                        st.rerun()

            sources = get_research_sources(project["id"])
            for src in sources:
                with st.container(border=True):
                    st.markdown(f"**{src['source_name']}** (`{display_or_unverified(src.get('verified_date'))}`)")
                    st.markdown(f"[{src['source_url']}]({src['source_url']})")
                    if src.get("covered_fields"):
                        st.caption(f"Covers: {src['covered_fields']}")
                    if st.button("Remove Source", key=f"del_src_{src['id']}"):
                        delete_research_source(src["id"])
                        st.rerun()

        # Online verification helper that NEVER overwrites manual data without approval
        with st.expander("🌐 Online Research & Verification (Review Before Applying)", expanded=False):
            st.caption(
                "Research missing information from a URL, web search, or official brochure PDF. "
                "Existing manual entries are protected and will NOT be overwritten unless you explicitly check them."
            )
            r_url = st.text_input("URL to inspect", placeholder="https://...", key=f"prof_res_url_{project['id']}")
            r_paste = st.text_area(
                "Or paste official brochure / portal text here",
                height=100,
                key=f"prof_res_paste_{project['id']}",
            )
            r_pdf = st.file_uploader("Or upload a PDF brochure to extract details", type=["pdf"], key=f"prof_res_pdf_{project['id']}")

            c_r1, c_r2 = st.columns(2)
            if c_r1.button("🔎 Search Public Web for This Project", key=f"prof_web_search_{project['id']}"):
                sr = search_public_web(f"DAMAC {project['name']} Dubai price handover payment plan")
                if sr["ok"] and sr["results"]:
                    st.session_state[f"prof_search_res_{project['id']}"] = sr["results"]
                else:
                    st.warning(sr.get("error") or "No search results returned.")

            if c_r2.button("⚡ Extract Fields from URL / Text / PDF", type="primary", key=f"prof_extract_{project['id']}"):
                combined_text = r_paste or ""
                used_url = r_url.strip()
                if r_url.strip():
                    fetched = fetch_url_content(r_url.strip())
                    if fetched["ok"]:
                        combined_text = fetched["text"] + "\n" + combined_text
                        used_url = fetched["url"]
                    else:
                        st.warning(fetched["error"])
                if r_pdf is not None:
                    combined_text += "\n" + extract_text_from_pdf_bytes(r_pdf.getvalue())
                    if not used_url:
                        used_url = f"Uploaded PDF: {r_pdf.name}"

                if combined_text.strip():
                    ext = extract_project_fields_from_text(combined_text, source_url=used_url, project_name_hint=project["name"])
                    st.session_state[f"prof_ext_{project['id']}"] = ext
                else:
                    st.error("Provide a reachable URL, pasted text, or a PDF file to extract data.")

            if st.session_state.get(f"prof_search_res_{project['id']}"):
                st.markdown("**Web Search Results:**")
                for item in st.session_state[f"prof_search_res_{project['id']}"]:
                    st.markdown(f"- [{item['title']}]({item['url']}) — {item['snippet']}")

            ext_data = st.session_state.get(f"prof_ext_{project['id']}")
            if ext_data:
                st.markdown("**Extracted Proposal (Review & Select Fields to Apply):**")
                st.warning("Missing / Still Unverified: " + ", ".join(ext_data["missing_fields"]))
                with st.form(f"approve_ext_{project['id']}"):
                    apply_fields: Dict[str, Any] = {}
                    field_pairs = [
                        ("community", "Community", project.get("community"), ext_data.get("community")),
                        ("exact_location", "Exact Location", project.get("exact_location"), ext_data.get("exact_location")),
                        ("project_type", "Project Type", project.get("project_type"), ext_data.get("project_type")),
                        ("expected_handover_date", "Expected Handover", project.get("expected_handover_date"), ext_data.get("expected_handover_date")),
                        ("description", "Description", project.get("description"), ext_data.get("description")),
                    ]
                    for key, label, cur_val, new_val in field_pairs:
                        if new_val:
                            is_empty = not (cur_val or "").strip()
                            chk = st.checkbox(
                                f"Apply {label}: '{str(new_val)[:120]}' (Current: '{display_or_unverified(cur_val)[:60]}')",
                                value=is_empty,
                            )
                            if chk:
                                apply_fields[key] = new_val

                    if ext_data.get("starting_price"):
                        cur_p = project.get("starting_price")
                        chk_p = st.checkbox(
                            f"Apply Published Starting Price: {format_aed(ext_data['starting_price'])} (Current: {format_aed(cur_p)})",
                            value=(cur_p is None),
                        )
                        if chk_p:
                            apply_fields["starting_price"] = ext_data["starting_price"]
                            apply_fields["starting_price_note"] = ext_data["starting_price_note"]

                    if st.form_submit_button("✅ Approve & Save Selected Fields", type="primary"):
                        if apply_fields:
                            apply_fields["info_last_verified"] = today_iso()
                            update_project(
                                project["id"],
                                apply_fields,
                                price_change_note="Approved from Online Research Assistant",
                                price_source_url=ext_data.get("source_url") or "",
                            )
                        if ext_data.get("source_url"):
                            add_research_source(
                                project["id"],
                                "Online Research Verification",
                                ext_data["source_url"],
                                ", ".join(apply_fields.keys()) or "Reviewed source",
                                today_iso(),
                            )
                        st.session_state.pop(f"prof_ext_{project['id']}", None)
                        st.success("Approved fields and source saved to SQLite.")
                        st.rerun()

    # ------------------------------------------------------------------
    # Delete Project with Confirmation
    # ------------------------------------------------------------------
    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
    with st.expander("⚠️ Danger Zone: Delete Project"):
        st.warning(
            f"Deleting **{project['name']}** permanently removes its unit configurations, individual units, "
            "payment plans, documents, price history, sources, and notes from SQLite."
        )
        confirm_chk = st.checkbox(
            f"I confirm I want to permanently delete {project['name']}",
            key=f"del_chk_{project['id']}",
        )
        confirm_text = st.text_input(
            f"Type '{project['name']}' to confirm deletion",
            key=f"del_txt_{project['id']}",
        )
        if st.button("🗑️ Permanently Delete Project", key=f"del_btn_{project['id']}"):
            if not confirm_chk or confirm_text.strip() != project["name"]:
                st.error("Confirmation checkbox and exact project name are required.")
            else:
                delete_project(project["id"])
                st.session_state.pop("selected_project_id", None)
                st.session_state["current_page"] = "Dashboard"
                st.success(f"Project '{project['name']}' deleted.")
                st.rerun()
