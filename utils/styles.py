"""Fast, compact Dark Navy & Gold styling, badges, and project cover image generator."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Optional

import streamlit as st
from PIL import Image, ImageDraw, ImageFont

from database import BASE_DIR, PROJECTS_UPLOADS_DIR, ensure_directories


def inject_custom_css() -> None:
    """Inject lightweight, responsive dark navy & gold inventory styling."""
    st.markdown(
        """
        <style>
        :root {
            --navy-950: #050A17;
            --navy-900: #081024;
            --navy-800: #0E1A36;
            --navy-700: #16264D;
            --gold-500: #D4AF37;
            --gold-300: #F5DC87;
            --text-primary: #F4F6FA;
            --text-muted: #9EB0CE;
            --border-gold: rgba(212, 175, 55, 0.28);
            --border-subtle: rgba(158, 176, 206, 0.16);
        }

        html, body, [class*="css"] {
            font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, 'Inter', sans-serif;
            color: var(--text-primary);
        }

        .stApp {
            background: linear-gradient(180deg, #0A142D 0%, #070E1F 55%, #050A17 100%);
        }

        /* Sleek compact Streamlit top header (prevents clipping hero below it) */
        header[data-testid="stHeader"] {
            height: 2.6rem !important;
            min-height: 2.6rem !important;
            background: rgba(7, 14, 31, 0.85) !important;
            border-bottom: 1px solid rgba(212, 175, 55, 0.14);
        }

        /* Tighter main canvas positioned cleanly below the 2.6rem header */
        [data-testid="stMainBlockContainer"],
        .block-container {
            padding-top: 3.1rem !important;
            padding-bottom: 1.5rem !important;
            padding-left: 1.5rem !important;
            padding-right: 1.5rem !important;
            max-width: 1420px;
        }

        /* Sidebar — remove dead top space and tighten nav rhythm */
        [data-testid="stSidebar"] {
            background: #070E20;
            border-right: 1px solid var(--border-gold);
        }

        [data-testid="stSidebarHeader"] {
            height: 2.2rem !important;
            min-height: 2.2rem !important;
            padding: 0.35rem 0.75rem 0 0.75rem !important;
            margin-bottom: 0 !important;
        }

        [data-testid="stSidebarUserContent"] {
            padding-top: 0.15rem !important;
            padding-bottom: 0.75rem !important;
        }

        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
            gap: 0.25rem !important;
        }

        [data-testid="stSidebar"] .stButton > button {
            width: 100%;
            justify-content: flex-start;
            text-align: left;
            background: transparent;
            border: 1px solid transparent;
            color: #C7D2E6;
            border-radius: 8px;
            padding: 0.36rem 0.72rem;
            min-height: 2.1rem;
            font-size: 0.85rem;
            font-weight: 500;
        }

        [data-testid="stSidebar"] .stButton > button:hover {
            background: rgba(212, 175, 55, 0.12);
            border-color: rgba(212, 175, 55, 0.35);
            color: #F5DC87;
        }

        [data-testid="stSidebar"] .stButton > button[kind="primary"] {
            background: rgba(212, 175, 55, 0.18);
            border: 1px solid rgba(212, 175, 55, 0.55);
            color: #F5DC87;
            font-weight: 700;
        }

        h1, h2 {
            font-family: 'Georgia', 'Times New Roman', serif !important;
            letter-spacing: 0.01em;
        }

        /* Slim Compact Page Header */
        .hub-hero {
            background: rgba(14, 26, 54, 0.92);
            border: 1px solid rgba(212, 175, 55, 0.32);
            border-left: 4px solid #D4AF37;
            border-radius: 12px;
            padding: 0.85rem 1.2rem;
            margin-bottom: 0.9rem;
        }

        .hub-eyebrow {
            color: #D4AF37;
            font-size: 0.7rem;
            font-weight: 700;
            letter-spacing: 0.16em;
            text-transform: uppercase;
            margin-bottom: 0.15rem;
        }

        .hub-title {
            font-family: 'Georgia', serif;
            font-size: 1.5rem;
            font-weight: 700;
            color: #FFFFFF;
            margin: 0;
            line-height: 1.2;
        }

        .hub-subtitle {
            color: #A6B6D2;
            font-size: 0.84rem;
            margin-top: 0.2rem;
        }

        /* Compact KPI Strip */
        .kpi-card {
            background: rgba(14, 26, 54, 0.88);
            border: 1px solid rgba(212, 175, 55, 0.24);
            border-radius: 10px;
            padding: 0.65rem 0.8rem;
            min-height: 82px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }

        .kpi-label {
            color: #96A9CA;
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            margin-bottom: 0.15rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .kpi-value {
            color: #F5DC87;
            font-size: clamp(0.95rem, 1.35vw, 1.3rem);
            font-weight: 700;
            line-height: 1.2;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .kpi-note {
            color: #7D91B5;
            font-size: 0.72rem;
            margin-top: 0.18rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        /* Sleek Inventory Cards */
        .project-card {
            background: rgba(13, 24, 51, 0.95);
            border: 1px solid rgba(212, 175, 55, 0.25);
            border-radius: 12px;
            overflow: hidden;
            margin-bottom: 0.45rem;
        }

        .project-card:hover {
            border-color: rgba(212, 175, 55, 0.62);
        }

        .project-card-body {
            padding: 0.8rem 0.95rem 0.85rem 0.95rem;
        }

        .project-card-head {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 0.5rem;
        }

        .project-card-title {
            font-family: 'Georgia', serif;
            font-size: 1.16rem;
            font-weight: 700;
            color: #FFFFFF;
            margin: 0;
        }

        .project-card-loc {
            color: #9EB0CE;
            font-size: 0.8rem;
            margin: 0.15rem 0 0.45rem 0;
        }

        .project-price {
            color: #F3D06B;
            font-size: 0.98rem;
            font-weight: 700;
            white-space: nowrap;
        }

        .inv-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0.35rem 0.75rem;
            margin-top: 0.55rem;
            padding-top: 0.5rem;
            border-top: 1px solid rgba(158, 176, 206, 0.12);
            font-size: 0.78rem;
        }

        .inv-cell-label {
            color: #7E92B6;
            font-size: 0.69rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }

        .inv-cell-val {
            color: #E2E8F4;
            font-weight: 600;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        /* Compact Card Cover Image height */
        [data-testid="stImage"] img {
            border-radius: 10px;
            max-height: 155px;
            object-fit: cover;
        }

        /* Badges */
        .badge-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.32rem;
            margin: 0.32rem 0 0.25rem 0;
        }

        .badge {
            display: inline-block;
            padding: 0.14rem 0.5rem;
            border-radius: 999px;
            font-size: 0.69rem;
            font-weight: 600;
        }

        .badge-gold {
            background: rgba(212, 175, 55, 0.15);
            color: #F5DC87;
            border: 1px solid rgba(212, 175, 55, 0.42);
        }

        .badge-green {
            background: rgba(34, 197, 94, 0.14);
            color: #86EFAC;
            border: 1px solid rgba(34, 197, 94, 0.38);
        }

        .badge-blue {
            background: rgba(59, 130, 246, 0.16);
            color: #93C5FD;
            border: 1px solid rgba(59, 130, 246, 0.4);
        }

        .badge-amber {
            background: rgba(245, 158, 11, 0.15);
            color: #FCD34D;
            border: 1px solid rgba(245, 158, 11, 0.4);
        }

        .badge-red {
            background: rgba(239, 68, 68, 0.15);
            color: #FCA5A5;
            border: 1px solid rgba(239, 68, 68, 0.4);
        }

        .badge-muted {
            background: rgba(148, 163, 184, 0.14);
            color: #CBD5E1;
            border: 1px solid rgba(148, 163, 184, 0.32);
        }

        /* Section headings */
        .section-heading {
            color: #D4AF37;
            font-size: 0.82rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.11em;
            margin-bottom: 0.65rem;
            border-bottom: 1px solid rgba(212, 175, 55, 0.22);
            padding-bottom: 0.35rem;
        }

        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 4px;
            flex-wrap: wrap !important;
            background-color: rgba(11, 20, 44, 0.85);
            padding: 4px;
            border-radius: 10px;
            border: 1px solid rgba(212, 175, 55, 0.2);
        }

        .stTabs [data-baseweb="tab"] {
            border-radius: 7px;
            color: #B4C2DC;
            font-weight: 600;
            font-size: 0.84rem;
            padding: 0.38rem 0.78rem;
        }

        .stTabs [aria-selected="true"] {
            background: rgba(212, 175, 55, 0.22);
            color: #F5DC87 !important;
            border: 1px solid rgba(212, 175, 55, 0.45);
        }

        /* Primary buttons */
        .stButton > button[kind="primary"], .stFormSubmitButton > button {
            background: linear-gradient(135deg, #D4AF37 0%, #B38E22 100%);
            color: #070E1F;
            font-weight: 700;
            border: none;
            border-radius: 8px;
        }

        .stButton > button[kind="primary"]:hover, .stFormSubmitButton > button:hover {
            background: linear-gradient(135deg, #E8C75A 0%, #C79F2B 100%);
            color: #050A17;
        }

        /* Compact expanders & sidebar branding */
        [data-testid="stExpander"] {
            background: rgba(13, 24, 52, 0.72);
            border: 1px solid rgba(212, 175, 55, 0.2);
            border-radius: 10px;
        }

        .sidebar-brand {
            padding: 0.15rem 0.3rem 0.55rem 0.3rem;
            border-bottom: 1px solid rgba(212, 175, 55, 0.24);
            margin-bottom: 0.35rem;
        }

        .sidebar-brand-title {
            font-family: 'Georgia', serif;
            color: #F5DC87;
            font-size: 1.08rem;
            font-weight: 700;
            letter-spacing: 0.03em;
            line-height: 1.15;
        }

        .sidebar-brand-sub {
            color: #8CA0C4;
            font-size: 0.68rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-top: 0.12rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero(eyebrow: str, title: str, subtitle: str) -> None:
    """Render a compact, high-clarity header bar."""
    st.markdown(
        f"""
        <div class="hub-hero">
            <div class="hub-eyebrow">{eyebrow}</div>
            <h1 class="hub-title">{title}</h1>
            <div class="hub-subtitle">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def status_badge_class(status: str) -> str:
    """Return CSS badge class matching status semantics."""
    s = (status or "").lower()
    if any(k in s for k in ("currently selling", "ready to move in", "completed", "available")):
        return "badge-green"
    if any(k in s for k in ("off-plan", "under construction", "near completion")):
        return "badge-blue"
    if any(k in s for k in ("limited", "reserved", "not launched")):
        return "badge-amber"
    if any(k in s for k in ("sold out", "sold", "unavailable")):
        return "badge-red"
    return "badge-muted"


def make_badge_html(label: str, css_class: Optional[str] = None) -> str:
    cls = css_class or status_badge_class(label)
    return f'<span class="badge {cls}">{label}</span>'


def generate_project_cover_image(
    project_name: str,
    community: str = "Dubai, UAE",
    project_type: str = "DAMAC Properties",
    filename: Optional[str] = None,
) -> str:
    """Create a sleek dark navy & gold cover PNG when no photo is uploaded."""
    ensure_directories()
    digest = hashlib.md5(project_name.encode("utf-8")).hexdigest()[:8]
    out_name = filename or f"generated_{digest}.png"
    out_path = PROJECTS_UPLOADS_DIR / out_name
    if out_path.exists():
        return out_path.relative_to(BASE_DIR).as_posix()

    width, height = 960, 360
    img = Image.new("RGB", (width, height), (9, 18, 41))
    draw = ImageDraw.Draw(img)

    for y in range(height):
        ratio = y / height
        r = int(9 + ratio * 10)
        g = int(18 + ratio * 16)
        b = int(41 + ratio * 30)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    seed_val = int(digest, 16)
    bar_x = 40
    idx = 0
    while bar_x < width - 40:
        bar_w = 34 + ((seed_val >> (idx % 16)) & 31)
        bar_h = 70 + ((seed_val >> ((idx * 3) % 20)) & 150)
        top_y = height - bar_h
        draw.rectangle([bar_x, top_y, bar_x + bar_w, height], fill=(16, 31, 68), outline=(28, 49, 98))
        for wy in range(top_y + 16, height - 18, 22):
            if (wy + idx) % 3 == 0:
                draw.rectangle([bar_x + 8, wy, bar_x + bar_w - 8, wy + 4], fill=(120, 96, 32))
        bar_x += bar_w + 10
        idx += 1

    draw.rectangle([16, 16, width - 16, height - 16], outline=(212, 175, 55), width=2)
    draw.line([(40, 86), (220, 86)], fill=(212, 175, 55), width=3)

    try:
        title_font = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", 46)
        sub_font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 22)
        tag_font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16)
    except OSError:
        title_font = ImageFont.load_default()
        sub_font = ImageFont.load_default()
        tag_font = ImageFont.load_default()

    draw.text((40, 42), "DAMAC PROPERTIES  |  DUBAI", fill=(212, 175, 55), font=tag_font)
    draw.text((40, 108), project_name.upper(), fill=(255, 255, 255), font=title_font)
    draw.text((40, 178), community or "Dubai, United Arab Emirates", fill=(205, 218, 240), font=sub_font)
    draw.text((40, 214), project_type or "Luxury Development", fill=(243, 208, 107), font=sub_font)
    draw.text((40, height - 46), "DAMAC PROPERTY HUB  •  LIVE INVENTORY", fill=(145, 165, 202), font=tag_font)

    img.save(out_path, format="PNG")
    return out_path.relative_to(BASE_DIR).as_posix()
