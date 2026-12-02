"""DAMAC PROPERTY HUB — Main Streamlit Application Entry Point."""

from __future__ import annotations

import streamlit as st

import database as db
from pages import (
    add_project,
    amenities,
    comparison,
    dashboard,
    documents,
    inventory,
    price_history,
    projects,
    settings,
)
from utils.seed_data import seed_initial_projects
from utils.styles import inject_custom_css

st.set_page_config(
    page_title="DAMAC PROPERTY HUB",
    page_icon="🏙️",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def _bootstrap_database() -> bool:
    """Initialize SQLite schema and initial 4 projects once per server startup."""
    db.init_db()
    seed_initial_projects()
    return True


_bootstrap_database()
inject_custom_css()

NAV_ITEMS = [
    ("Dashboard", "📊 Dashboard"),
    ("All Projects", "🏢 All Projects"),
    ("Add New Project", "➕ Add New Project"),
    ("Unit Inventory", "🗝️ Unit Inventory"),
    ("Compare Projects", "⚖️ Compare Projects"),
    ("Amenities Directory", "🌴 Amenities Directory"),
    ("Documents & Brochures", "📁 Documents & Brochures"),
    ("Price History", "📈 Price History"),
    ("Settings", "⚙️ Settings"),
]

if "current_page" not in st.session_state:
    st.session_state["current_page"] = "Dashboard"


def main() -> None:
    """Render sidebar navigation, quick project jump, and active page."""
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="sidebar-brand-title">DAMAC PROPERTY HUB</div>
                <div class="sidebar-brand-sub">Dubai Real Estate Inventory</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        active = st.session_state.get("current_page", "Dashboard")
        for key, label in NAV_ITEMS:
            is_active = active == key or (active == "Project Profile" and key == "All Projects")
            if st.button(
                label,
                key=f"nav_{key}",
                width="stretch",
                type="primary" if is_active else "secondary",
            ):
                st.session_state["current_page"] = key
                st.rerun()

        # Quick Project Jump for 1-click access from anywhere
        st.markdown("---")
        st.caption("**QUICK OPEN PROJECT**")
        all_projects = db.get_all_projects()
        if all_projects:
            selected_pid = st.session_state.get("selected_project_id")
            for p in all_projects[:6]:
                is_open = active == "Project Profile" and selected_pid == p["id"]
                if st.button(
                    f"🏙️ {p['name']}",
                    key=f"sb_proj_{p['id']}",
                    width="stretch",
                    type="primary" if is_open else "secondary",
                ):
                    st.session_state["selected_project_id"] = p["id"]
                    st.session_state["current_page"] = "Project Profile"
                    st.rerun()

    page = st.session_state.get("current_page", "Dashboard")

    if page == "Dashboard":
        dashboard.render()
    elif page == "All Projects":
        projects.render_all_projects()
    elif page == "Project Profile":
        projects.render_project_profile()
    elif page == "Add New Project":
        add_project.render()
    elif page == "Unit Inventory":
        inventory.render()
    elif page == "Compare Projects":
        comparison.render()
    elif page == "Amenities Directory":
        amenities.render()
    elif page == "Documents & Brochures":
        documents.render()
    elif page == "Price History":
        price_history.render()
    elif page == "Settings":
        settings.render()
    else:
        dashboard.render()


if __name__ == "__main__":
    main()
