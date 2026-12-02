"""Add New Project & Online Research Assistant page."""

from __future__ import annotations

import streamlit as st

from database import (
    AMENITY_CATEGORIES,
    BEDROOM_OPTIONS,
    CONFIG_AVAILABILITY_OPTIONS,
    CONSTRUCTION_STATUS_OPTIONS,
    PROPERTY_TYPE_OPTIONS,
    SALES_STATUS_OPTIONS,
    add_project_note,
    add_research_source,
    add_unit_configuration,
    create_or_get_amenity,
    create_project,
    get_all_amenities,
    get_project_by_name,
    link_amenity_to_project,
    save_payment_plan,
    save_project_image,
    save_uploaded_document,
    set_project_amenities,
    today_iso,
)
from utils.helpers import validate_payment_plan
from utils.research import (
    extract_project_fields_from_text,
    extract_text_from_pdf_bytes,
    fetch_url_content,
    search_public_web,
)
from utils.styles import generate_project_cover_image, render_hero


def render() -> None:
    """Render Add New Project (Manual Form + Online Research Workflow)."""
    render_hero(
        "PORTFOLIO EXPANSION",
        "ADD NEW DAMAC PROJECT",
        "Create a new project manually or research public DAMAC sources with structured review before saving.",
    )

    tab_manual, tab_research = st.tabs(["📝 Complete Manual Entry", "🌐 Online Research Assistant (Review & Approve)"])

    # ------------------------------------------------------------------
    # TAB 1: Manual Add Project Form
    # ------------------------------------------------------------------
    with tab_manual:
        prefill = st.session_state.get("research_prefill") or {}
        if prefill:
            st.info(
                f"Pre-filled from Online Research ({prefill.get('source_url') or 'Review'}). "
                "Verify every field and click Save Project below to store in SQLite."
            )
            if st.button("Clear Research Pre-fill", key="clear_prefill_btn"):
                st.session_state.pop("research_prefill", None)
                st.rerun()

        all_amenities = get_all_amenities()
        amenity_map = {a["id"]: f"[{a['category']}] {a['name']}" for a in all_amenities}

        with st.form("add_new_project_form"):
            st.markdown('<div class="section-heading">1. General Overview & Location</div>', unsafe_allow_html=True)
            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("Project Name *", value=prefill.get("name") or "", placeholder="e.g., DAMAC BAY 2")
                developer = st.text_input("Developer", value=prefill.get("developer") or "DAMAC Properties")
                community = st.text_input("Community", value=prefill.get("community") or "", placeholder="e.g., Dubai Harbour")
                exact_location = st.text_input("Exact Location", value=prefill.get("exact_location") or "")
                full_address = st.text_input("Full Address", value="")
                google_maps = st.text_input("Google Maps URL", placeholder="https://www.google.com/maps/...")
            with c2:
                property_category = st.text_input("Property Category", placeholder="e.g., Branded Residences / Waterfront")
                project_type = st.text_input(
                    "Project Type",
                    value=prefill.get("project_type") or "",
                    placeholder="e.g., Apartments & Penthouses",
                )
                building_cluster = st.text_input("Building / Cluster Information", placeholder="e.g., 2 Towers, 45 Storeys")
                project_launch = st.text_input("Project Launch Date", placeholder="Leave blank if Not verified")
                sales_launch = st.text_input("Sales Launch Date", placeholder="Leave blank if Not verified")
                verified_date = st.text_input("Information Last Verified", value=prefill.get("verified_date") or today_iso())

            description = st.text_area("Project Description", value=prefill.get("description") or "", height=100)

            st.markdown('<div class="section-heading">2. Sales & Construction Status</div>', unsafe_allow_html=True)
            s1, s2, s3 = st.columns(3)
            sales_default = prefill.get("sales_status") or "Sales status unverified"
            const_default = prefill.get("construction_status") or "Construction status unverified"
            with s1:
                sales_status = st.selectbox(
                    "Sales Status",
                    SALES_STATUS_OPTIONS,
                    index=SALES_STATUS_OPTIONS.index(sales_default) if sales_default in SALES_STATUS_OPTIONS else 4,
                )
                expected_handover = st.text_input(
                    "Expected Handover Date",
                    value=prefill.get("expected_handover_date") or "",
                    placeholder="e.g., Q4 2029",
                )
            with s2:
                construction_status = st.selectbox(
                    "Construction Status",
                    CONSTRUCTION_STATUS_OPTIONS,
                    index=CONSTRUCTION_STATUS_OPTIONS.index(const_default) if const_default in CONSTRUCTION_STATUS_OPTIONS else 5,
                )
                actual_handover = st.text_input("Actual Handover Date", placeholder="Leave blank if not handed over")
            with s3:
                has_progress = st.checkbox("Construction progress % is verified", value=False)
                progress_pct = st.slider("Construction Progress (%)", 0, 100, 0)

            st.markdown('<div class="section-heading">3. Published Starting Price & Initial Unit Configuration</div>', unsafe_allow_html=True)
            p1, p2 = st.columns([1, 2])
            with p1:
                starting_price = st.number_input(
                    "Published Starting Price (AED, 0 = Not verified)",
                    min_value=0.0,
                    value=float(prefill.get("starting_price") or 0),
                    step=10000.0,
                )
            with p2:
                starting_price_note = st.text_input(
                    "Starting Price Clarification",
                    value=prefill.get("starting_price_note") or "",
                    placeholder="Published starting price (live unit availability unverified)",
                )

            uc1, uc2, uc3, uc4 = st.columns(4)
            add_initial_cfg = st.checkbox("Add an initial unit configuration now", value=bool(prefill.get("starting_price")))
            with uc1:
                cfg_label = st.text_input("Unit Type Label", value="1BR Apartment")
                cfg_bed = st.selectbox("Bedrooms", BEDROOM_OPTIONS, index=1)
            with uc2:
                cfg_ptype = st.selectbox("Property Type", PROPERTY_TYPE_OPTIONS, index=0)
                cfg_avail = st.selectbox("Config Availability", CONFIG_AVAILABILITY_OPTIONS, index=3)
            with uc3:
                cfg_min_a = st.number_input("Min Area (sq. ft.)", min_value=0.0, value=0.0, step=10.0)
                cfg_max_a = st.number_input("Max Area (sq. ft.)", min_value=0.0, value=0.0, step=10.0)
            with uc4:
                cfg_sp = st.number_input(
                    "Config Starting Price (AED)",
                    min_value=0.0,
                    value=float(prefill.get("starting_price") or 0),
                    step=10000.0,
                )
                cfg_cnt = st.number_input("Verified Available Units (-1 = Unverified)", min_value=-1, value=-1, step=1)

            st.markdown('<div class="section-heading">4. Payment Plan</div>', unsafe_allow_html=True)
            pp_prefill = prefill.get("payment_plan") or {}
            add_pp = st.checkbox("Add initial payment plan", value=bool(pp_prefill.get("plan_name")))
            pp_name = st.text_input("Payment Plan Name", value=pp_prefill.get("plan_name") or "Standard Payment Plan")
            pp1, pp2, pp3, pp4 = st.columns(4)
            bk_pct = pp1.number_input("Booking (%)", 0.0, 100.0, float(pp_prefill.get("booking_pct") or 20.0), 1.0)
            dc_pct = pp2.number_input("During Construction (%)", 0.0, 100.0, float(pp_prefill.get("during_construction_pct") or 40.0), 1.0)
            ho_pct = pp3.number_input("On Handover (%)", 0.0, 100.0, float(pp_prefill.get("on_handover_pct") or 40.0), 1.0)
            po_pct = pp4.number_input("Post-Handover (%)", 0.0, 100.0, float(pp_prefill.get("post_handover_pct") or 0.0), 1.0)
            pp_desc = st.text_input("Payment Plan Description", value=pp_prefill.get("description") or "")

            st.markdown('<div class="section-heading">5. Amenities & Connectivity</div>', unsafe_allow_html=True)
            selected_aids = st.multiselect(
                "Select Amenities from Directory",
                options=list(amenity_map.keys()),
                format_func=lambda aid: amenity_map[aid],
            )
            custom_amenity_str = st.text_input(
                "Add New Custom Amenities (comma-separated, optional)",
                placeholder="e.g., Private Marina Berth, Rooftop Infinity Pool",
            )
            custom_amenity_cat = st.selectbox("Category for New Custom Amenities", AMENITY_CATEGORIES, index=0)

            l1, l2 = st.columns(2)
            with l1:
                nearby_metro = st.text_input("Nearby Metro Stations", placeholder="Not verified")
                nearby_malls = st.text_input("Nearby Malls", placeholder="Not verified")
                nearby_schools = st.text_input("Nearby Schools", placeholder="Not verified")
            with l2:
                nearby_hospitals = st.text_input("Hospitals", placeholder="Not verified")
                nearby_airports = st.text_input("Airports", placeholder="Not verified")
                major_roads = st.text_input("Major Roads", placeholder="Not verified")
            travel_times = st.text_area("Verified Travel Times (do not invent)", height=80)

            st.markdown('<div class="section-heading">6. Media, Brochure, Research Source & Notes</div>', unsafe_allow_html=True)
            m1, m2 = st.columns(2)
            with m1:
                cover_photo = st.file_uploader("Upload Project Cover Photo", type=["png", "jpg", "jpeg", "webp"])
                source_url = st.text_input("Primary Research Source URL", value=prefill.get("source_url") or "")
            with m2:
                brochure_file = st.file_uploader("Upload Initial Brochure (PDF/Image)", type=["pdf", "png", "jpg", "jpeg"])
                notes_text = st.text_area("Internal Notes / Sales Remarks", height=80)

            submitted = st.form_submit_button("💾 Save New Project to SQLite", type="primary", use_container_width=True)

            if submitted:
                clean_name = name.strip()
                if not clean_name:
                    st.error("Project Name is required.")
                elif get_project_by_name(clean_name):
                    st.error(f"A project named '{clean_name}' already exists. Open its profile to edit it.")
                else:
                    try:
                        cover_path = generate_project_cover_image(
                            clean_name,
                            community.strip() or "Dubai, UAE",
                            project_type.strip() or "DAMAC Properties",
                        )
                        pid = create_project(
                            {
                                "name": clean_name,
                                "developer": developer.strip() or "DAMAC Properties",
                                "description": description.strip(),
                                "community": community.strip(),
                                "exact_location": exact_location.strip(),
                                "full_address": full_address.strip(),
                                "google_maps_url": google_maps.strip(),
                                "project_launch_date": project_launch.strip(),
                                "sales_launch_date": sales_launch.strip(),
                                "property_category": property_category.strip(),
                                "project_type": project_type.strip(),
                                "building_cluster_info": building_cluster.strip(),
                                "sales_status": sales_status,
                                "construction_status": construction_status,
                                "expected_handover_date": expected_handover.strip(),
                                "actual_handover_date": actual_handover.strip(),
                                "construction_progress": float(progress_pct) if has_progress else None,
                                "status_last_verified": verified_date.strip(),
                                "starting_price": starting_price if starting_price > 0 else None,
                                "starting_price_note": starting_price_note.strip(),
                                "image_path": cover_path,
                                "nearby_metro": nearby_metro.strip(),
                                "nearby_malls": nearby_malls.strip(),
                                "nearby_schools": nearby_schools.strip(),
                                "nearby_hospitals": nearby_hospitals.strip(),
                                "nearby_airports": nearby_airports.strip(),
                                "major_roads": major_roads.strip(),
                                "travel_times": travel_times.strip(),
                                "info_last_verified": verified_date.strip(),
                                "source_url": source_url.strip(),
                            }
                        )

                        if cover_photo is not None:
                            save_project_image(pid, cover_photo.name, cover_photo.getvalue())

                        if brochure_file is not None:
                            save_uploaded_document(
                                pid,
                                f"{clean_name} Brochure",
                                "Project brochures",
                                brochure_file.name,
                                brochure_file.getvalue(),
                                file_type=brochure_file.type or "",
                            )

                        if add_initial_cfg and cfg_label.strip():
                            add_unit_configuration(
                                pid,
                                {
                                    "unit_type": cfg_label.strip(),
                                    "bedrooms": cfg_bed,
                                    "property_type": cfg_ptype,
                                    "min_area_sqft": cfg_min_a if cfg_min_a > 0 else None,
                                    "max_area_sqft": cfg_max_a if cfg_max_a > 0 else None,
                                    "starting_price_aed": cfg_sp if cfg_sp > 0 else None,
                                    "availability": cfg_avail,
                                    "available_units_count": int(cfg_cnt) if cfg_cnt >= 0 else None,
                                    "source_url": source_url.strip(),
                                    "last_verified": verified_date.strip(),
                                },
                            )

                        if add_pp:
                            _, pp_ok, pp_msg = validate_payment_plan(bk_pct, dc_pct, ho_pct, po_pct)
                            save_payment_plan(
                                pid,
                                {
                                    "plan_name": pp_name.strip() or "Standard Payment Plan",
                                    "booking_pct": bk_pct,
                                    "during_construction_pct": dc_pct,
                                    "on_handover_pct": ho_pct,
                                    "post_handover_pct": po_pct,
                                    "description": pp_desc.strip(),
                                    "is_verified": bool(source_url.strip()),
                                    "source_url": source_url.strip(),
                                },
                            )
                            if not pp_ok:
                                st.warning(f"Saved project, note on payment plan: {pp_msg}")

                        final_aids = list(selected_aids)
                        if custom_amenity_str.strip():
                            for item in custom_amenity_str.split(","):
                                if item.strip():
                                    final_aids.append(create_or_get_amenity(item.strip(), custom_amenity_cat, is_custom=True))
                        if final_aids:
                            set_project_amenities(pid, final_aids)

                        if source_url.strip():
                            add_research_source(
                                pid,
                                "Primary Project Source",
                                source_url.strip(),
                                "Initial project creation",
                                verified_date.strip(),
                            )

                        if notes_text.strip():
                            add_project_note(pid, "Internal Note", notes_text.strip())

                        st.session_state.pop("research_prefill", None)
                        st.session_state["selected_project_id"] = pid
                        st.success(f"Project '{clean_name}' created and saved to SQLite!")
                        st.info("Opening the complete project profile...")
                        st.session_state["current_page"] = "Project Profile"
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Error creating project: {exc}")

    # ------------------------------------------------------------------
    # TAB 2: Online Research Assistant (5-step review workflow)
    # ------------------------------------------------------------------
    with tab_research:
        st.markdown(
            """
            **Online Research Workflow:**
            1. Search public portals or provide an official DAMAC URL / Brochure PDF / pasted text.
            2. Review the **extracted information** and **source links**.
            3. Inspect the **highlighted missing / unverified fields**.
            4. Edit any extracted fields before saving.
            5. Approve and save directly into SQLite (nothing is saved automatically without your approval).
            """
        )

        r1, r2 = st.columns([1.4, 1.6])
        with r1:
            res_proj_name = st.text_input("Project Name to Research *", placeholder="e.g., DAMAC Bay 2", key="res_new_name")
        with r2:
            res_url = st.text_input("Official DAMAC or Portal URL (optional)", placeholder="https://...", key="res_new_url")

        res_paste = st.text_area(
            "Or paste text from DAMAC website / brochure / UAE portal",
            height=120,
            key="res_new_paste",
        )
        res_pdf = st.file_uploader("Or upload DAMAC Brochure PDF to extract fields", type=["pdf"], key="res_new_pdf")

        b1, b2 = st.columns(2)
        if b1.button("🔎 1. Search Public Web Sources", use_container_width=True, key="res_web_btn"):
            if not res_proj_name.strip():
                st.error("Enter a project name to search.")
            else:
                sr = search_public_web(f"DAMAC {res_proj_name.strip()} Dubai price handover payment plan")
                if sr["ok"] and sr["results"]:
                    st.session_state["new_proj_search_results"] = sr["results"]
                else:
                    st.warning(sr.get("error") or "No search results returned.")

        if b2.button("⚡ 2. Extract Information for Review", type="primary", use_container_width=True, key="res_extract_btn"):
            combined = res_paste or ""
            source_used = res_url.strip()
            if res_url.strip():
                fetched = fetch_url_content(res_url.strip())
                if fetched["ok"]:
                    combined = fetched["text"] + "\n" + combined
                    source_used = fetched["url"]
                else:
                    st.warning(fetched["error"])
            if res_pdf is not None:
                combined += "\n" + extract_text_from_pdf_bytes(res_pdf.getvalue())
                if not source_used:
                    source_used = f"Brochure PDF: {res_pdf.name}"

            # If only web search snippets are available and user didn't paste text
            if not combined.strip() and st.session_state.get("new_proj_search_results"):
                snippets = "\n".join(
                    f"{r['title']}. {r['snippet']} ({r['url']})"
                    for r in st.session_state["new_proj_search_results"]
                )
                combined = snippets
                if not source_used:
                    source_used = st.session_state["new_proj_search_results"][0]["url"]

            if not combined.strip():
                st.error("Run a web search, provide a reachable URL, paste source text, or upload a PDF brochure first.")
            else:
                extracted = extract_project_fields_from_text(
                    combined,
                    source_url=source_used,
                    project_name_hint=res_proj_name.strip(),
                )
                st.session_state["new_proj_extracted"] = extracted

        if st.session_state.get("new_proj_search_results"):
            with st.expander("🔗 Public Search Results Discovered", expanded=True):
                for item in st.session_state["new_proj_search_results"]:
                    st.markdown(f"- **[{item['title']}]({item['url']})**  \n  {item['snippet']}")

        ext = st.session_state.get("new_proj_extracted")
        if ext:
            st.divider()
            st.subheader("Review & Edit Extracted Project Data")
            if ext.get("source_url"):
                st.markdown(f"**Source Link:** [{ext['source_url']}]({ext['source_url']})  •  Verified: `{ext['verified_date']}`")

            st.warning(
                "**Missing / Unverified Fields (will be marked 'Not verified' unless completed):**\n- "
                + "\n- ".join(ext["missing_fields"])
            )

            with st.form("approve_new_researched_project"):
                ed1, ed2 = st.columns(2)
                with ed1:
                    r_name = st.text_input("Project Name *", value=ext.get("name") or res_proj_name)
                    r_comm = st.text_input("Community", value=ext.get("community") or "")
                    r_loc = st.text_input("Exact Location", value=ext.get("exact_location") or "")
                    r_ptype = st.text_input("Project Type", value=ext.get("project_type") or "")
                    r_ho = st.text_input("Expected Handover Date", value=ext.get("expected_handover_date") or "")
                with ed2:
                    r_sales = st.selectbox(
                        "Sales Status",
                        SALES_STATUS_OPTIONS,
                        index=SALES_STATUS_OPTIONS.index(ext["sales_status"]) if ext.get("sales_status") in SALES_STATUS_OPTIONS else 4,
                    )
                    r_const = st.selectbox(
                        "Construction Status",
                        CONSTRUCTION_STATUS_OPTIONS,
                        index=CONSTRUCTION_STATUS_OPTIONS.index(ext["construction_status"])
                        if ext.get("construction_status") in CONSTRUCTION_STATUS_OPTIONS
                        else 5,
                    )
                    r_price = st.number_input(
                        "Published Starting Price (AED, 0 = Not verified)",
                        min_value=0.0,
                        value=float(ext.get("starting_price") or 0),
                        step=10000.0,
                    )
                    r_src = st.text_input("Source URL", value=ext.get("source_url") or "")

                r_desc = st.text_area("Extracted Description", value=ext.get("description") or "", height=95)

                st.caption(
                    f"Detected Bedrooms: {', '.join(ext.get('bedrooms_detected') or []) or 'Not verified'}  |  "
                    f"Detected Amenities: {len(ext.get('amenities') or [])}"
                )

                col_app1, col_app2 = st.columns(2)
                approve_save = col_app1.form_submit_button("✅ Approve & Save Directly to SQLite", type="primary")
                send_to_full_form = col_app2.form_submit_button("📋 Load into Full Manual Form for More Details")

                if approve_save:
                    clean_rname = r_name.strip()
                    if not clean_rname:
                        st.error("Project name is required.")
                    elif get_project_by_name(clean_rname):
                        st.error(f"Project '{clean_rname}' already exists.")
                    else:
                        cover = generate_project_cover_image(
                            clean_rname,
                            r_comm.strip() or "Dubai, UAE",
                            r_ptype.strip() or "DAMAC Properties",
                        )
                        pid = create_project(
                            {
                                "name": clean_rname,
                                "developer": "DAMAC Properties",
                                "description": r_desc.strip(),
                                "community": r_comm.strip(),
                                "exact_location": r_loc.strip(),
                                "project_type": r_ptype.strip(),
                                "sales_status": r_sales,
                                "construction_status": r_const,
                                "expected_handover_date": r_ho.strip(),
                                "status_last_verified": today_iso(),
                                "starting_price": r_price if r_price > 0 else None,
                                "starting_price_note": (
                                    f"Published starting price from researched source ({r_src.strip()}); live unit availability unverified."
                                    if r_price > 0
                                    else ""
                                ),
                                "image_path": cover,
                                "info_last_verified": today_iso(),
                                "source_url": r_src.strip(),
                            }
                        )
                        if r_src.strip():
                            add_research_source(
                                pid,
                                "Researched Public Source",
                                r_src.strip(),
                                "Approved initial extraction",
                                today_iso(),
                            )
                        pp = ext.get("payment_plan") or {}
                        if pp.get("plan_name"):
                            save_payment_plan(
                                pid,
                                {
                                    "plan_name": pp["plan_name"],
                                    "booking_pct": pp["booking_pct"],
                                    "during_construction_pct": pp["during_construction_pct"],
                                    "on_handover_pct": pp["on_handover_pct"],
                                    "post_handover_pct": pp["post_handover_pct"],
                                    "description": pp["description"],
                                    "is_verified": bool(r_src.strip()),
                                    "source_url": r_src.strip(),
                                },
                            )
                        for cat, label in ext.get("amenities") or []:
                            aid = create_or_get_amenity(label, cat, is_custom=True)
                            link_amenity_to_project(pid, aid)

                        add_project_note(
                            pid,
                            "Verification Log",
                            "Missing/Unverified at import: " + "; ".join(ext["missing_fields"]),
                        )
                        st.session_state.pop("new_proj_extracted", None)
                        st.session_state["selected_project_id"] = pid
                        st.success(f"Approved and saved '{clean_rname}' to SQLite!")
                        st.session_state["current_page"] = "Project Profile"
                        st.rerun()

                if send_to_full_form:
                    ext["name"] = r_name.strip()
                    ext["community"] = r_comm.strip()
                    ext["exact_location"] = r_loc.strip()
                    ext["project_type"] = r_ptype.strip()
                    ext["expected_handover_date"] = r_ho.strip()
                    ext["sales_status"] = r_sales
                    ext["construction_status"] = r_const
                    ext["starting_price"] = r_price if r_price > 0 else None
                    ext["source_url"] = r_src.strip()
                    ext["description"] = r_desc.strip()
                    st.session_state["research_prefill"] = ext
                    st.success("Loaded into the Complete Manual Entry tab. Switch to that tab to finish editing & save.")
