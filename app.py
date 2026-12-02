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

# Ensure SQLite schema & initial 4 projects are initialized on startup
db.init_db()
seed_initial_projects()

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
    """Render sidebar navigation and active page."""
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="sidebar-brand-title">DAMAC PROPERTY HUB</div>
                <div class="sidebar-brand-sub">Dubai Real Estate Command</div>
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
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                st.session_state["current_page"] = key
                st.rerun()

        st.markdown("<div style='height:1.2rem;'></div>", unsafe_allow_html=True)
        metrics = db.get_dashboard_metrics()
        st.markdown("---")
        st.caption(
            f"**Portfolio:** {metrics['total_projects']} Projects  \n"
            f"**Documents:** {metrics['total_documents']} Files  \n"
            f"**Storage:** SQLite Persistent DB"
        )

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
