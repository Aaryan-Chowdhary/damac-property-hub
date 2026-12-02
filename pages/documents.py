"""Documents & Brochures central library page."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from database import (
    DOCUMENT_CATEGORIES,
    delete_document,
    get_all_projects,
    get_project_documents,
    save_uploaded_document,
)
from utils.helpers import render_document_preview
from utils.styles import render_hero


def render() -> None:
    """Render Documents & Brochures page."""
    render_hero(
        "DOCUMENT VAULT",
        "DOCUMENTS & BROCHURES",
        "Upload, categorize, preview, and download DAMAC brochures, floor plans, masterplans, price lists, and availability sheets.",
    )

    projects = get_all_projects()
    if not projects:
        st.info("Create a project first before uploading documents.")
        return

    with st.expander("📤 Upload New Document", expanded=True):
        with st.form("global_doc_upload"):
            u1, u2 = st.columns(2)
            with u1:
                proj_id = st.selectbox(
                    "Project *",
                    options=[p["id"] for p in projects],
                    format_func=lambda pid: next(p["name"] for p in projects if p["id"] == pid),
                )
                doc_cat = st.selectbox("Document Category *", DOCUMENT_CATEGORIES)
                doc_title = st.text_input("Document Title *", placeholder="e.g., Chelsea Residences Official Brochure")
            with u2:
                uploaded = st.file_uploader(
                    "File (PDF, Image, Excel, CSV) *",
                    type=["pdf", "png", "jpg", "jpeg", "webp", "xlsx", "xls", "csv"],
                )
                notes = st.text_area("Notes (optional)", height=70)

            if st.form_submit_button("💾 Upload & Save Document", type="primary"):
                if uploaded is None:
                    st.error("Please select a file to upload.")
                else:
                    save_uploaded_document(
                        proj_id,
                        doc_title.strip() or uploaded.name,
                        doc_cat,
                        uploaded.name,
                        uploaded.getvalue(),
                        file_type=uploaded.type or "",
                        notes=notes.strip(),
                    )
                    st.success(f"Uploaded '{uploaded.name}' and linked to project.")
                    st.rerun()

    st.divider()
    docs = get_project_documents()

    f1, f2, f3 = st.columns(3)
    with f1:
        f_proj = st.multiselect("Filter by Project", [p["name"] for p in projects])
    with f2:
        f_cat = st.multiselect("Filter by Category", DOCUMENT_CATEGORIES)
    with f3:
        f_q = st.text_input("Search Title / Filename", placeholder="brochure, floorplan...")

    filtered = [
        d
        for d in docs
        if (not f_proj or d["project_name"] in f_proj)
        and (not f_cat or d["category"] in f_cat)
        and (not f_q.strip() or f_q.strip().lower() in (d["title"] + " " + d["file_name"]).lower())
    ]

    st.caption(f"Showing {len(filtered)} document(s)")
    if not filtered:
        st.info("No documents uploaded yet matching your filters. Use the uploader above to store project brochures or floor plans.")
        return

    summary_df = pd.DataFrame(
        [
            {
                "ID": d["id"],
                "Project": d["project_name"],
                "Category": d["category"],
                "Title": d["title"],
                "File Name": d["file_name"],
                "Size (KB)": round((d.get("file_size_bytes") or 0) / 1024, 1),
                "Uploaded At": d["uploaded_at"],
            }
            for d in filtered
        ]
    )
    st.dataframe(summary_df, use_container_width=True, hide_index=True)

    for doc in filtered:
        with st.expander(f"📄 {doc['project_name']} — [{doc['category']}] {doc['title']}"):
            st.caption(f"File: `{doc['file_name']}`  •  Uploaded: {doc['uploaded_at']}")
            if doc.get("notes"):
                st.write(doc["notes"])
            render_document_preview(doc)
            if st.button("🗑️ Delete Document", key=f"global_del_doc_{doc['id']}"):
                delete_document(doc["id"])
                st.success("Document deleted.")
                st.rerun()
