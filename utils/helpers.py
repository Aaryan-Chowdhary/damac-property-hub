"""Formatting, validation, import/export, and document preview helpers."""

from __future__ import annotations

import io
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pymupdf
import pandas as pd
import streamlit as st

from database import (
    BASE_DIR,
    BEDROOM_OPTIONS,
    PROPERTY_TYPE_OPTIONS,
    UNIT_AVAILABILITY_OPTIONS,
)


def resolve_upload_path(stored_path: Optional[str]) -> Optional[Path]:
    """Resolve stored file path across Windows and Linux environments."""
    if not stored_path:
        return None
    p = Path(stored_path)
    if p.exists():
        return p
    normalized = stored_path.replace("\\", "/")
    if "uploads/" in normalized:
        rel = normalized[normalized.index("uploads/") :]
        candidate = BASE_DIR / rel
        if candidate.exists():
            return candidate
    candidate = BASE_DIR / normalized
    return candidate if candidate.exists() else None


def format_aed(amount: Optional[float], fallback: str = "Not verified") -> str:
    """Format an AED currency amount cleanly."""
    if amount is None:
        return fallback
    try:
        val = float(amount)
        if val <= 0:
            return fallback
        return f"AED {val:,.0f}"
    except (TypeError, ValueError):
        return fallback


def format_sqft_range(min_sqft: Optional[float], max_sqft: Optional[float], fallback: str = "Not verified") -> str:
    """Format square footage range or single value."""
    try:
        lo = float(min_sqft) if min_sqft is not None and float(min_sqft) > 0 else None
    except (TypeError, ValueError):
        lo = None
    try:
        hi = float(max_sqft) if max_sqft is not None and float(max_sqft) > 0 else None
    except (TypeError, ValueError):
        hi = None

    if lo and hi and abs(lo - hi) > 1:
        return f"{lo:,.0f} – {hi:,.0f} sq. ft."
    if lo:
        return f"~{lo:,.0f} sq. ft."
    if hi:
        return f"~{hi:,.0f} sq. ft."
    return fallback


def display_or_unverified(value: Any, fallback: str = "Not verified") -> str:
    """Return string representation or 'Not verified' when blank/None."""
    if value is None:
        return fallback
    text = str(value).strip()
    return text if text else fallback


def validate_payment_plan(
    booking_pct: float,
    during_construction_pct: float,
    on_handover_pct: float,
    post_handover_pct: float,
) -> Tuple[float, bool, str]:
    """Validate that payment plan percentages total 100%."""
    total = round(
        float(booking_pct or 0)
        + float(during_construction_pct or 0)
        + float(on_handover_pct or 0)
        + float(post_handover_pct or 0),
        2,
    )
    is_valid = abs(total - 100.0) <= 0.01
    if is_valid:
        msg = f"Valid payment plan: percentages total {total:.2f}% (100%)."
    elif total == 0:
        msg = "Payment plan percentages are currently 0% (Not verified)."
    else:
        diff = 100.0 - total
        direction = "short by" if diff > 0 else "exceeds 100% by"
        msg = f"Payment plan total is {total:.2f}% ({direction} {abs(diff):.2f}%). Must equal 100%."
    return total, is_valid, msg


def render_document_preview(doc: Dict[str, Any]) -> None:
    """Render inline preview (images or PDF pages via PyMuPDF) and download button."""
    resolved = resolve_upload_path(doc.get("file_path"))
    file_name = doc.get("file_name") or "document"
    if resolved is None:
        st.warning(f"File missing on disk: `{doc.get('file_path') or ''}`")
        return

    file_bytes = resolved.read_bytes()
    ext = resolved.suffix.lower()

    st.download_button(
        label=f"⬇ Download {file_name}",
        data=file_bytes,
        file_name=file_name,
        mime=doc.get("file_type") or "application/octet-stream",
        key=f"dl_doc_{doc['id']}_{file_name}",
    )

    if ext in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
        st.image(file_bytes, caption=doc.get("title") or file_name, use_container_width=True)
    elif ext == ".pdf":
        try:
            pdf = pymupdf.open(stream=file_bytes, filetype="pdf")
            total_pages = len(pdf)
            st.caption(f"PDF Preview ({total_pages} page{'s' if total_pages != 1 else ''})")
            max_preview = min(total_pages, 3)
            for idx in range(max_preview):
                page = pdf[idx]
                pix = page.get_pixmap(dpi=130)
                st.image(pix.tobytes("png"), caption=f"Page {idx + 1} of {total_pages}", use_container_width=True)
            if total_pages > 3:
                st.info(f"Showing first 3 of {total_pages} pages. Download the PDF to view all pages.")
            pdf.close()
        except Exception as exc:
            st.warning(f"Could not render inline PDF preview: {exc}")
    else:
        st.info("Inline preview is available for PDFs and images. Use the download button above for this file type.")


def inventory_template_dataframe() -> pd.DataFrame:
    """Return a clean sample template DataFrame for CSV/Excel import."""
    return pd.DataFrame(
        [
            {
                "project_name": "LILAC",
                "unit_number": "SAMPLE-101",
                "bedrooms": "1BR",
                "floor": "5",
                "property_type": "Apartment",
                "area_sqft": 780,
                "selling_price_aed": 1320000,
                "view_type": "Golf Course",
                "availability": "Unverified",
                "payment_plan": "50/50",
                "handover_date": "June 2030",
                "source_note": "Replace with verified unit sheet row",
            }
        ]
    )


def dataframe_to_excel_bytes(df: pd.DataFrame, sheet_name: str = "Unit_Inventory") -> bytes:
    """Export a DataFrame to formatted Excel (.xlsx) bytes."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    return buffer.getvalue()


def parse_inventory_upload(uploaded_file) -> Tuple[Optional[pd.DataFrame], List[str]]:
    """Parse uploaded CSV or Excel unit inventory file and validate columns."""
    errors: List[str] = []
    try:
        name = uploaded_file.name.lower()
        if name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        elif name.endswith((".xlsx", ".xls")):
            df = pd.read_excel(uploaded_file)
        else:
            return None, ["Unsupported file format. Please upload a .csv or .xlsx file."]
    except Exception as exc:
        return None, [f"Failed to read file: {exc}"]

    if df.empty:
        return None, ["The uploaded file contains no rows."]

    # Normalize column names
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    rename_map = {
        "project": "project_name",
        "unit": "unit_number",
        "unit_no": "unit_number",
        "bedroom": "bedrooms",
        "bedroom_configuration": "bedrooms",
        "type": "property_type",
        "area": "area_sqft",
        "size": "area_sqft",
        "price": "selling_price_aed",
        "selling_price": "selling_price_aed",
        "view": "view_type",
        "status": "availability",
    }
    df = df.rename(columns=rename_map)

    required = {"project_name", "unit_number"}
    missing = required - set(df.columns)
    if missing:
        return None, [f"Missing required columns: {', '.join(sorted(missing))}. Required: project_name, unit_number."]

    # Ensure defaults & sanitize
    if "bedrooms" not in df.columns:
        df["bedrooms"] = "1BR"
    if "property_type" not in df.columns:
        df["property_type"] = "Apartment"
    if "availability" not in df.columns:
        df["availability"] = "Unverified"

    df["bedrooms"] = df["bedrooms"].apply(
        lambda v: str(v).strip() if str(v).strip() in BEDROOM_OPTIONS else "1BR"
    )
    df["property_type"] = df["property_type"].apply(
        lambda v: str(v).strip() if str(v).strip() in PROPERTY_TYPE_OPTIONS else "Apartment"
    )
    df["availability"] = df["availability"].apply(
        lambda v: str(v).strip() if str(v).strip() in UNIT_AVAILABILITY_OPTIONS else "Unverified"
    )

    for num_col in ("area_sqft", "selling_price_aed"):
        if num_col in df.columns:
            df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

    return df, errors
