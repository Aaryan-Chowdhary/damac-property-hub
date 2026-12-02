"""Premium Dark Navy & Gold styling, badges, and bespoke placeholder card generator."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Optional

import streamlit as st
from PIL import Image, ImageDraw, ImageFont

from database import BASE_DIR, PROJECTS_UPLOADS_DIR, ensure_directories


def inject_custom_css() -> None:
    """Inject luxury dark navy & gold CSS styling across the Streamlit app."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

        :root {
            --navy-950: #050A17;
            --navy-900: #070E1F;
            --navy-800: #0F1B38;
            --navy-700: #16264D;
            --navy-600: #1F3466;
            --gold-500: #D4AF37;
            --gold-400: #E8C75A;
            --gold-300: #F5DC87;
            --gold-600: #A88620;
            --text-primary: #F4F6FA;
            --text-muted: #A3B2CC;
            --border-gold: rgba(212, 175, 55, 0.28);
            --border-subtle: rgba(163, 178, 204, 0.16);
        }

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            color: var(--text-primary);
        }

        .stApp {
            background: radial-gradient(circle at top right, #122146 0%, #070E1F 48%, #050A17 100%);
        }

        /* Sidebar styling */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #091229 0%, #050A17 100%);
            border-right: 1px solid var(--border-gold);
        }

        [data-testid="stSidebar"] .stButton > button {
            width: 100%;
            justify-content: flex-start;
            text-align: left;
            background: transparent;
            border: 1px solid transparent;
            color: #C7D2E6;
            border-radius: 10px;
            padding: 0.62rem 0.9rem;
            font-weight: 500;
            transition: all 0.2s ease;
        }

        [data-testid="stSidebar"] .stButton > button:hover {
            background: rgba(212, 175, 55, 0.12);
            border-color: rgba(212, 175, 55, 0.35);
            color: #F5DC87;
        }

        [data-testid="stSidebar"] .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, rgba(212, 175, 55, 0.22), rgba(212, 175, 55, 0.08));
            border: 1px solid rgba(212, 175, 55, 0.58);
            color: #F5DC87;
            font-weight: 700;
            box-shadow: 0 4px 16px rgba(212, 175, 55, 0.14);
        }

        /* Headings */
        h1, h2, .brand-serif {
            font-family: 'Playfair Display', Georgia, serif !important;
            letter-spacing: 0.01em;
        }

        /* Top Hero Banner */
        .hub-hero {
            background: linear-gradient(135deg, rgba(22, 38, 77, 0.94) 0%, rgba(11, 20, 44, 0.96) 100%);
            border: 1px solid rgba(212, 175, 55, 0.36);
            border-radius: 16px;
            padding: 1.35rem 1.65rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
        }

        .hub-eyebrow {
            color: #D4AF37;
            font-size: 0.74rem;
            font-weight: 700;
            letter-spacing: 0.18em;
            text-transform: uppercase;
            margin-bottom: 0.25rem;
        }

        .hub-title {
            font-family: 'Playfair Display', Georgia, serif;
            font-size: 1.95rem;
            font-weight: 700;
            color: #FFFFFF;
            margin: 0;
            line-height: 1.2;
        }

        .hub-subtitle {
            color: #A9B8D4;
            font-size: 0.94rem;
            margin-top: 0.35rem;
        }

        /* KPI Cards */
        .kpi-card {
            background: linear-gradient(160deg, rgba(18, 32, 68, 0.92), rgba(10, 18, 40, 0.95));
            border: 1px solid rgba(212, 175, 55, 0.25);
            border-radius: 14px;
            padding: 1rem 1.15rem;
            box-shadow: 0 8px 22px rgba(0, 0, 0, 0.28);
            height: 100%;
        }

        .kpi-label {
            color: #9FB0CF;
            font-size: 0.76rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin-bottom: 0.35rem;
        }

        .kpi-value {
            color: #F5DC87;
            font-size: 1.7rem;
            font-weight: 700;
            line-height: 1.15;
        }

        .kpi-note {
            color: #7D91B5;
            font-size: 0.76rem;
            margin-top: 0.3rem;
        }

        /* Project Cards */
        .project-card {
            background: linear-gradient(180deg, rgba(16, 29, 62, 0.95) 0%, rgba(10, 19, 42, 0.98) 100%);
            border: 1px solid rgba(212, 175, 55, 0.26);
            border-radius: 16px;
            overflow: hidden;
            box-shadow: 0 10px 28px rgba(0, 0, 0, 0.34);
            margin-bottom: 0.65rem;
            transition: transform 0.2s ease, border-color 0.2s ease;
        }

        .project-card:hover {
            border-color: rgba(212, 175, 55, 0.62);
        }

        .project-card-body {
            padding: 1rem 1.15rem 1.1rem 1.15rem;
        }

        .project-card-title {
            font-family: 'Playfair Display', Georgia, serif;
            font-size: 1.32rem;
            font-weight: 700;
            color: #FFFFFF;
            margin: 0 0 0.22rem 0;
        }

        .project-card-loc {
            color: #A9B8D4;
            font-size: 0.85rem;
            margin-bottom: 0.65rem;
        }

        .project-price {
            color: #F3D06B;
            font-size: 1.08rem;
            font-weight: 700;
            margin: 0.45rem 0 0.6rem 0;
        }

        .project-meta-row {
            display: flex;
            justify-content: space-between;
            font-size: 0.82rem;
            color: #C7D2E6;
            padding: 0.24rem 0;
            border-bottom: 1px solid rgba(163, 178, 204, 0.1);
        }

        .project-meta-label {
            color: #8CA0C4;
        }

        /* Status Badges */
        .badge-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.4rem;
            margin: 0.55rem 0 0.35rem 0;
        }

        .badge {
            display: inline-block;
            padding: 0.2rem 0.58rem;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.02em;
        }

        .badge-gold {
            background: rgba(212, 175, 55, 0.16);
            color: #F5DC87;
            border: 1px solid rgba(212, 175, 55, 0.45);
        }

        .badge-green {
            background: rgba(34, 197, 94, 0.15);
            color: #86EFAC;
            border: 1px solid rgba(34, 197, 94, 0.4);
        }

        .badge-blue {
            background: rgba(59, 130, 246, 0.18);
            color: #93C5FD;
            border: 1px solid rgba(59, 130, 246, 0.42);
        }

        .badge-amber {
            background: rgba(245, 158, 11, 0.16);
            color: #FCD34D;
            border: 1px solid rgba(245, 158, 11, 0.42);
        }

        .badge-red {
            background: rgba(239, 68, 68, 0.16);
            color: #FCA5A5;
            border: 1px solid rgba(239, 68, 68, 0.42);
        }

        .badge-muted {
            background: rgba(148, 163, 184, 0.14);
            color: #CBD5E1;
            border: 1px solid rgba(148, 163, 184, 0.35);
        }

        /* Section Panels */
        .section-panel {
            background: rgba(13, 24, 52, 0.85);
            border: 1px solid rgba(212, 175, 55, 0.22);
            border-radius: 14px;
            padding: 1.15rem 1.25rem;
            margin-bottom: 1rem;
        }

        .section-heading {
            color: #D4AF37;
            font-size: 0.86rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.12em;
            margin-bottom: 0.75rem;
            border-bottom: 1px solid rgba(212, 175, 55, 0.22);
            padding-bottom: 0.4rem;
        }

        /* Tabs styling */
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            background-color: rgba(11, 20, 44, 0.8);
            padding: 6px;
            border-radius: 12px;
            border: 1px solid rgba(212, 175, 55, 0.2);
        }

        .stTabs [data-baseweb="tab"] {
            border-radius: 8px;
            color: #B4C2DC;
            font-weight: 600;
            padding: 0.45rem 0.9rem;
        }

        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, rgba(212, 175, 55, 0.25), rgba(212, 175, 55, 0.1));
            color: #F5DC87 !important;
            border: 1px solid rgba(212, 175, 55, 0.48);
        }

        /* Primary buttons */
        .stButton > button[kind="primary"], .stFormSubmitButton > button {
            background: linear-gradient(135deg, #D4AF37 0%, #B38E22 100%);
            color: #070E1F;
            font-weight: 700;
            border: none;
            border-radius: 10px;
        }

        .stButton > button[kind="primary"]:hover, .stFormSubmitButton > button:hover {
            background: linear-gradient(135deg, #E8C75A 0%, #C79F2B 100%);
            color: #050A17;
        }

        /* Dataframes & inputs */
        [data-testid="stExpander"] {
            background: rgba(13, 24, 52, 0.75);
            border: 1px solid rgba(212, 175, 55, 0.22);
            border-radius: 12px;
        }

        .sidebar-brand {
            padding: 0.75rem 0.5rem 1rem 0.5rem;
            border-bottom: 1px solid rgba(212, 175, 55, 0.24);
            margin-bottom: 0.9rem;
        }

        .sidebar-brand-title {
            font-family: 'Playfair Display', Georgia, serif;
            color: #F5DC87;
            font-size: 1.24rem;
            font-weight: 700;
            letter-spacing: 0.04em;
            line-height: 1.2;
        }

        .sidebar-brand-sub {
            color: #8CA0C4;
            font-size: 0.75rem;
            letter-spacing: 0.1em;
            text-transform: uppercase;
            margin-top: 0.2rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero(eyebrow: str, title: str, subtitle: str) -> None:
    """Render a consistent luxury header banner for any page."""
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
    """Create a crisp architectural dark navy & gold cover PNG when no photo is uploaded."""
    ensure_directories()
    digest = hashlib.md5(project_name.encode("utf-8")).hexdigest()[:8]
    out_name = filename or f"generated_{digest}.png"
    out_path = PROJECTS_UPLOADS_DIR / out_name
    if out_path.exists():
        return out_path.relative_to(BASE_DIR).as_posix()

    width, height = 960, 480
    img = Image.new("RGB", (width, height), (9, 18, 41))
    draw = ImageDraw.Draw(img)

    # Subtle vertical navy gradient
    for y in range(height):
        ratio = y / height
        r = int(9 + ratio * 12)
        g = int(18 + ratio * 18)
        b = int(41 + ratio * 34)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Architectural skyline silhouette in subtle dark navy
    seed_val = int(digest, 16)
    bar_x = 40
    idx = 0
    while bar_x < width - 40:
        bar_w = 34 + ((seed_val >> (idx % 16)) & 31)
        bar_h = 90 + ((seed_val >> ((idx * 3) % 20)) & 195)
        top_y = height - bar_h
        draw.rectangle([bar_x, top_y, bar_x + bar_w, height], fill=(16, 31, 68), outline=(28, 49, 98))
        # Subtle gold window accents
        for wy in range(top_y + 18, height - 20, 24):
            if (wy + idx) % 3 == 0:
                draw.rectangle([bar_x + 8, wy, bar_x + bar_w - 8, wy + 4], fill=(120, 96, 32))
        bar_x += bar_w + 10
        idx += 1

    # Gold architectural frame
    draw.rectangle([20, 20, width - 20, height - 20], outline=(212, 175, 55), width=2)
    draw.line([(44, 118), (240, 118)], fill=(212, 175, 55), width=3)

    # Load fonts cleanly with fallback
    try:
        title_font = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", 54)
        sub_font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 24)
        tag_font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 18)
    except OSError:
        title_font = ImageFont.load_default()
        sub_font = ImageFont.load_default()
        tag_font = ImageFont.load_default()

    draw.text((44, 62), "DAMAC PROPERTIES  |  DUBAI", fill=(212, 175, 55), font=tag_font)
    draw.text((44, 145), project_name.upper(), fill=(255, 255, 255), font=title_font)
    draw.text((44, 222), community or "Dubai, United Arab Emirates", fill=(205, 218, 240), font=sub_font)
    draw.text((44, 262), project_type or "Luxury Development", fill=(243, 208, 107), font=sub_font)
    draw.text(
        (44, height - 62),
        "DAMAC PROPERTY HUB  •  PROJECT PORTFOLIO",
        fill=(145, 165, 202),
        font=tag_font,
    )

    img.save(out_path, format="PNG")
    return out_path.relative_to(BASE_DIR).as_posix()
