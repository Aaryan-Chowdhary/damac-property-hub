"""Unit Inventory management page with filters, CRUD, and CSV/Excel import & export."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from database import (
    BEDROOM_OPTIONS,
    PROPERTY_TYPE_OPTIONS,
    UNIT_AVAILABILITY_OPTIONS,
    delete_individual_unit,
    get_all_projects,
    get_individual_units,
    get_project_by_name,
    update_individual_unit,
    upsert_individual_unit,
)
from utils.helpers import (
    dataframe_to_excel_bytes,
    format_aed,
    inventory_template_dataframe,
    parse_inventory_upload,
)
from utils.styles import render_hero


def render() -> None:
    """Render the Unit Inventory page."""
    render_hero(
        "LIVE & VERIFIED UNIT TRACKER",
        "UNIT INVENTORY",
        "Manage unit-level inventory across DAMAC projects. Only mark units as Available when confirmed by official availability sheets.",
    )

    projects = get_all_projects()
    if not projects:
        st.info("Add a project first before tracking individual units.")
        return

    proj_id_to_name = {p["id"]: p["name"] for p in projects}
    proj_name_to_id = {p["name"]: p["id"] for p in projects}
    units = get_individual_units()

    # Compact 1-row Filter Toolbar + Popover
    max_price = int(max([u["selling_price_aed"] for u in units if u.get("selling_price_aed")] or [20_000_000]))
    max_area = int(max([u["area_sqft"] for u in units if u.get("area_sqft")] or [15_000]))

    f1, f2, f3, f4, f5 = st.columns([1.4, 1.1, 1.1, 1.1, 1.0])
    with f1:
        f_proj = st.multiselect("Project", options=[p["name"] for p in projects], placeholder="All Projects", label_visibility="collapsed", key="inv_f_proj")
    with f2:
        f_bed = st.multiselect("Bedrooms", options=BEDROOM_OPTIONS, placeholder="Bedrooms", label_visibility="collapsed", key="inv_f_bed")
    with f3:
        f_ptype = st.multiselect("Property Type", options=PROPERTY_TYPE_OPTIONS, placeholder="Type", label_visibility="collapsed", key="inv_f_ptype")
    with f4:
        f_avail = st.multiselect("Availability", options=UNIT_AVAILABILITY_OPTIONS, placeholder="Availability", label_visibility="collapsed", key="inv_f_avail")
    with f5:
        with st.popover("⚙️ Budget & Area", width="stretch"):
            f_budget = st.slider("Budget Range (AED)", 0, max(max_price, 20_000_000), (0, max(max_price, 20_000_000)), step=50_000, key="inv_f_budget")
            f_area = st.slider("Area Range (sq. ft.)", 0, max(max_area, 15_000), (0, max(max_area, 15_000)), step=50, key="inv_f_area")

    filtered_units = []
    for u in units:
        if f_proj and u["project_name"] not in f_proj:
            continue
        if f_bed and u["bedrooms"] not in f_bed:
            continue
        if f_ptype and u["property_type"] not in f_ptype:
            continue
        if f_avail and u["availability"] not in f_avail:
            continue
        sp = u.get("selling_price_aed")
        if sp is not None and not (f_budget[0] <= float(sp) <= f_budget[1]):
            continue
        ar = u.get("area_sqft")
        if ar is not None and not (f_area[0] <= float(ar) <= f_area[1]):
            continue
        filtered_units.append(u)

    # KPI Summary Row
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Filtered Units", len(filtered_units))
    k2.metric("Available", sum(1 for u in filtered_units if u["availability"] == "Available"))
    k3.metric("Reserved", sum(1 for u in filtered_units if u["availability"] == "Reserved"))
    k4.metric("Sold / Unavailable", sum(1 for u in filtered_units if u["availability"] in ("Sold", "Unavailable")))

    # Display Table
    if filtered_units:
        df_view = pd.DataFrame(
            [
                {
                    "ID": u["id"],
                    "Project": u["project_name"],
                    "Unit Number": u["unit_number"],
                    "Bedrooms": u["bedrooms"],
                    "Floor": u.get("floor") or "Not verified",
                    "Property Type": u["property_type"],
                    "Area (sq. ft.)": u.get("area_sqft"),
                    "Selling Price (AED)": u.get("selling_price_aed"),
                    "Price / sq. ft.": u.get("price_per_sqft"),
                    "View": u.get("view_type") or "Not verified",
                    "Availability": u["availability"],
                    "Payment Plan": u.get("payment_plan") or "Not verified",
                    "Handover": u.get("handover_date") or "Not verified",
                    "Last Updated": u["last_updated"],
                }
                for u in filtered_units
            ]
        )
        st.dataframe(df_view, width="stretch", hide_index=True)

        # Export Buttons
        ex1, ex2, _ = st.columns([1, 1, 2])
        ex1.download_button(
            "⬇ Export Filtered CSV",
            data=df_view.to_csv(index=False).encode("utf-8"),
            file_name="damac_unit_inventory.csv",
            mime="text/csv",
            width="stretch",
        )
        ex2.download_button(
            "⬇ Export Filtered Excel (.xlsx)",
            data=dataframe_to_excel_bytes(df_view),
            file_name="damac_unit_inventory.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
        )
    else:
        st.info(
            "No individual unit records match the filters (by default, live unit availability is not fabricated during seeding). "
            "Add verified units below or import an official availability sheet via CSV/Excel."
        )

    st.divider()

    # Add / Edit / Import Tabs
    t_add, t_edit, t_imp = st.tabs(["➕ Add Unit", "✏️ Edit / Delete Unit", "📥 Import / Export CSV & Excel"])

    with t_add:
        with st.form("add_unit_inv_form"):
            a1, a2, a3 = st.columns(3)
            with a1:
                u_proj_id = st.selectbox(
                    "Project *",
                    options=list(proj_id_to_name.keys()),
                    format_func=lambda pid: proj_id_to_name[pid],
                )
                u_num = st.text_input("Unit Number *", placeholder="e.g., LILAC-0804")
                u_bed = st.selectbox("Bedroom Configuration", BEDROOM_OPTIONS, index=1)
                u_floor = st.text_input("Floor", placeholder="e.g., 8")
            with a2:
                u_ptype = st.selectbox("Property Type", PROPERTY_TYPE_OPTIONS, index=0)
                u_area = st.number_input("Area (sq. ft.)", min_value=0.0, value=0.0, step=10.0)
                u_price = st.number_input("Selling Price (AED)", min_value=0.0, value=0.0, step=10000.0)
                u_view = st.text_input("View", placeholder="e.g., Golf Course / Sea View")
            with a3:
                u_avail = st.selectbox("Availability", UNIT_AVAILABILITY_OPTIONS, index=4)
                u_pp = st.text_input("Payment Plan", placeholder="e.g., 60/40")
                u_ho = st.text_input("Handover Date", placeholder="e.g., Q4 2029")
                u_src = st.text_input("Verification Source / Note", placeholder="e.g., Official Availability Sheet")

            if st.form_submit_button("💾 Save Unit to Inventory", type="primary"):
                if not u_num.strip():
                    st.error("Unit Number is required.")
                else:
                    upsert_individual_unit(
                        {
                            "project_id": u_proj_id,
                            "unit_number": u_num.strip(),
                            "bedrooms": u_bed,
                            "floor": u_floor.strip(),
                            "property_type": u_ptype,
                            "area_sqft": u_area if u_area > 0 else None,
                            "selling_price_aed": u_price if u_price > 0 else None,
                            "view_type": u_view.strip(),
                            "availability": u_avail,
                            "payment_plan": u_pp.strip(),
                            "handover_date": u_ho.strip(),
                            "source_note": u_src.strip(),
                        }
                    )
                    st.success(f"Unit '{u_num.strip()}' saved to SQLite inventory.")
                    st.rerun()

    with t_edit:
        if not units:
            st.info("No units available to edit.")
        else:
            sel_uid = st.selectbox(
                "Select Unit to Edit or Delete",
                options=[u["id"] for u in units],
                format_func=lambda uid: next(
                    f"{x['project_name']} — {x['unit_number']} ({x['bedrooms']}, {x['availability']})"
                    for x in units
                    if x["id"] == uid
                ),
            )
            target = next(x for x in units if x["id"] == sel_uid)
            with st.form(f"edit_unit_form_{sel_uid}"):
                e1, e2, e3 = st.columns(3)
                with e1:
                    eu_num = st.text_input("Unit Number", value=target["unit_number"])
                    eu_bed = st.selectbox("Bedrooms", BEDROOM_OPTIONS, index=BEDROOM_OPTIONS.index(target["bedrooms"]) if target["bedrooms"] in BEDROOM_OPTIONS else 0)
                    eu_floor = st.text_input("Floor", value=target.get("floor") or "")
                with e2:
                    eu_ptype = st.selectbox("Property Type", PROPERTY_TYPE_OPTIONS, index=PROPERTY_TYPE_OPTIONS.index(target["property_type"]) if target["property_type"] in PROPERTY_TYPE_OPTIONS else 0)
                    eu_area = st.number_input("Area (sq. ft.)", min_value=0.0, value=float(target.get("area_sqft") or 0), step=10.0)
                    eu_price = st.number_input("Selling Price (AED)", min_value=0.0, value=float(target.get("selling_price_aed") or 0), step=10000.0)
                with e3:
                    eu_view = st.text_input("View", value=target.get("view_type") or "")
                    eu_avail = st.selectbox("Availability", UNIT_AVAILABILITY_OPTIONS, index=UNIT_AVAILABILITY_OPTIONS.index(target["availability"]) if target["availability"] in UNIT_AVAILABILITY_OPTIONS else 4)
                    eu_pp = st.text_input("Payment Plan", value=target.get("payment_plan") or "")
                    eu_ho = st.text_input("Handover Date", value=target.get("handover_date") or "")

                b_upd, b_del = st.columns([2, 1])
                upd_btn = b_upd.form_submit_button("💾 Update Unit", type="primary")
                del_btn = b_del.form_submit_button("🗑️ Delete Unit")

                if upd_btn:
                    update_individual_unit(
                        sel_uid,
                        {
                            "unit_number": eu_num.strip(),
                            "bedrooms": eu_bed,
                            "floor": eu_floor.strip(),
                            "property_type": eu_ptype,
                            "area_sqft": eu_area if eu_area > 0 else None,
                            "selling_price_aed": eu_price if eu_price > 0 else None,
                            "view_type": eu_view.strip(),
                            "availability": eu_avail,
                            "payment_plan": eu_pp.strip(),
                            "handover_date": eu_ho.strip(),
                        },
                    )
                    st.success("Unit updated in SQLite.")
                    st.rerun()

                if del_btn:
                    delete_individual_unit(sel_uid)
                    st.success("Unit deleted from inventory.")
                    st.rerun()

    with t_imp:
        tmpl = inventory_template_dataframe()
        tc1, tc2 = st.columns(2)
        tc1.download_button(
            "⬇ Download CSV Import Template",
            data=tmpl.to_csv(index=False).encode("utf-8"),
            file_name="damac_inventory_template.csv",
            mime="text/csv",
        )
        tc2.download_button(
            "⬇ Download Excel Import Template (.xlsx)",
            data=dataframe_to_excel_bytes(tmpl, sheet_name="Template"),
            file_name="damac_inventory_template.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        imp_file = st.file_uploader("Upload Unit Inventory CSV or Excel (.xlsx)", type=["csv", "xlsx", "xls"], key="inv_import_uploader")
        if imp_file is not None:
            parsed_df, errs = parse_inventory_upload(imp_file)
            if errs:
                for e in errs:
                    st.error(e)
            elif parsed_df is not None:
                st.write(f"Preview ({len(parsed_df)} rows detected):")
                st.dataframe(parsed_df.head(20), width="stretch", hide_index=True)

                if st.button("✅ Confirm & Import Rows into SQLite", type="primary", key="confirm_inv_import"):
                    imported = 0
                    skipped = []
                    for _, row in parsed_df.iterrows():
                        pname = str(row.get("project_name") or "").strip()
                        pid = proj_name_to_id.get(pname)
                        if not pid:
                            proj_rec = get_project_by_name(pname)
                            pid = proj_rec["id"] if proj_rec else None
                        if not pid:
                            skipped.append(f"{pname} / {row.get('unit_number')} (unknown project)")
                            continue
                        upsert_individual_unit(
                            {
                                "project_id": pid,
                                "unit_number": str(row.get("unit_number") or "").strip(),
                                "bedrooms": str(row.get("bedrooms") or "1BR"),
                                "floor": "" if pd.isna(row.get("floor")) else str(row.get("floor")),
                                "property_type": str(row.get("property_type") or "Apartment"),
                                "area_sqft": None if pd.isna(row.get("area_sqft")) else float(row.get("area_sqft")),
                                "selling_price_aed": None if pd.isna(row.get("selling_price_aed")) else float(row.get("selling_price_aed")),
                                "view_type": "" if pd.isna(row.get("view_type")) else str(row.get("view_type")),
                                "availability": str(row.get("availability") or "Unverified"),
                                "payment_plan": "" if pd.isna(row.get("payment_plan")) else str(row.get("payment_plan")),
                                "handover_date": "" if pd.isna(row.get("handover_date")) else str(row.get("handover_date")),
                                "source_note": "" if pd.isna(row.get("source_note")) else str(row.get("source_note")),
                            }
                        )
                        imported += 1
                    st.success(f"Imported/updated {imported} units in SQLite.")
                    if skipped:
                        st.warning("Skipped rows with unmatched project names: " + ", ".join(skipped[:10]))
                    st.rerun()
