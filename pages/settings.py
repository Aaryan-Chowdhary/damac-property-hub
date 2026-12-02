"""Settings & Database Administration page."""

from __future__ import annotations

import os
from pathlib import Path

import streamlit as st

from database import (
    DB_PATH,
    create_database_backup,
    get_all_settings,
    get_dashboard_metrics,
    update_setting,
)
from utils.seed_data import seed_initial_projects
from utils.styles import render_hero


def render() -> None:
    """Render Application Settings & Database Maintenance page."""
    render_hero(
        "SYSTEM & DATA GOVERNANCE",
        "SETTINGS",
        "Manage workspace preferences, inspect SQLite database persistence, and create local backups.",
    )

    settings = get_all_settings()
    metrics = get_dashboard_metrics()

    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.subheader("Workspace Preferences")
        with st.form("settings_form"):
            advisor = st.text_input("Advisor / Owner Name", value=settings.get("advisor_name", "DAMAC Private Advisor"))
            company = st.text_input("Header Label", value=settings.get("company_label", "DAMAC Properties | Dubai"))
            stale_days = st.number_input(
                "Verification Reminder Threshold (Days)",
                min_value=7,
                max_value=365,
                value=int(settings.get("stale_verification_days", "60") or 60),
            )
            show_badges = st.checkbox(
                "Highlight unverified fields clearly across views",
                value=settings.get("show_unverified_badges", "true") == "true",
            )
            if st.form_submit_button("💾 Save Settings", type="primary"):
                update_setting("advisor_name", advisor.strip())
                update_setting("company_label", company.strip())
                update_setting("stale_verification_days", str(int(stale_days)))
                update_setting("show_unverified_badges", "true" if show_badges else "false")
                st.success("Settings saved to SQLite.")
                st.rerun()

    with c2:
        st.subheader("SQLite Database Status & Backup")
        db_size_kb = os.path.getsize(DB_PATH) / 1024 if Path(DB_PATH).exists() else 0
        st.markdown(f"**Database File:** `{DB_PATH}`")
        st.markdown(f"**File Size:** `{db_size_kb:.1f} KB`")
        st.markdown(
            f"**Stored Records:** {metrics['total_projects']} Projects • "
            f"{metrics['total_documents']} Documents"
        )

        if st.button("📦 Create Instant SQLite Backup", type="primary", use_container_width=True):
            backup_path = create_database_backup()
            st.success(f"Backup created: `{backup_path}`")

        if Path(DB_PATH).exists():
            st.download_button(
                "⬇ Download SQLite Database (.db)",
                data=Path(DB_PATH).read_bytes(),
                file_name="damac_database.db",
                mime="application/octet-stream",
                use_container_width=True,
            )

        st.divider()
        st.caption("Initial Seed Check: Ensures LILAC, DAMAC ISLANDS, CHELSEA, and SAFA GATE exist if database is empty.")
        if st.button("🌱 Verify / Seed Initial 4 Projects (if DB empty)", use_container_width=True):
            did_seed = seed_initial_projects()
            if did_seed:
                st.success("Seeded the 4 initial DAMAC projects.")
                st.rerun()
            else:
                st.info("Database already contains projects; no duplicate seed rows added.")
