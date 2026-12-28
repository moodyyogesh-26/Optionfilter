import streamlit as st
import pandas as pd
import requests
import math
import os
import time
import gzip
import shutil
import json
import re
from datetime import datetime, timedelta, timezone
from requests.adapters import HTTPAdapter
import concurrent.futures
import zipfile
import io
import hashlib
import html as html_lib
from urllib.parse import parse_qs, urlparse

# IST Offset
IST_OFFSET = timedelta(hours=5, minutes=30)
IST = timezone(IST_OFFSET)

def get_ist_now():
    return datetime.now(IST)

# Set page configuration
st.set_page_config(
    page_title="Option Filter",
    page_icon="📈",
    layout="wide"
)

# Theme System (Adapts automatically to Streamlit's built-in Light / Dark theme)
THEMES = {
    "light": {
        "sidebar_bg": "#f0f2f6",
        "surface": "#ffffff",
        "surface_alt": "#f1f5f9",
        "border": "#e2e8f0",
        "text": "#0f172a",
        "muted": "#64748b",
        "cell_text": "#0f172a",
        "filtered_bg": "#e2e8f0",
        "filtered_text": "#0f172a",
        "topbar_grad": "linear-gradient(135deg, #ffffff 0%, #f1f5f9 100%)",
        "pill_bg": "#ffffff",
        "pill_text": "#334155",
        "live_bg": "#ecfdf5",
        "live_border": "#a7f3d0",
        "live_text": "#065f46",
        "cached_bg": "#fffbeb",
        "cached_border": "#fde68a",
        "cached_text": "#92400e",
        "exp_bg": "#eff6ff",
        "exp_border": "#bfdbfe",
        "exp_text": "#1e40af",
        "dte_bg": "#dbeafe",
        "dte_text": "#1d4ed8",
        "ce_bg": "#ecfdf5",
        "ce_border": "#6ee7b7",
        "ce_text": "#047857",
        "ce_accent": "#059669",
        "ce_grad": "linear-gradient(90deg, rgba(16, 185, 129, 0.14) 0%, rgba(16, 185, 129, 0.04) 48%, #ffffff 100%)",
        "pe_bg": "#fef2f2",
        "pe_border": "#fca5a5",
        "pe_text": "#b91c1c",
        "pe_accent": "#dc2626",
        "pe_grad": "linear-gradient(90deg, rgba(239, 68, 68, 0.14) 0%, rgba(239, 68, 68, 0.04) 48%, #ffffff 100%)",
        "spot_bg": "#eff6ff",
        "spot_border": "#93c5fd",
        "spot_text": "#1d4ed8",
        "spot_accent": "#2563eb",
        "spot_grad": "linear-gradient(90deg, rgba(37, 99, 235, 0.14) 0%, rgba(37, 99, 235, 0.04) 48%, #ffffff 100%)",
        "kpi_green": "#059669",
        "kpi_blue": "#0284c7",
    },
    "dark": {
        "sidebar_bg": "#262730",
        "surface": "#111827",
        "surface_alt": "#1e293b",
        "border": "#1f2937",
        "text": "#f1f5f9",
        "muted": "#94a3b8",
        "cell_text": "#f1f5f9",
        "filtered_bg": "#334155",
        "filtered_text": "#f8fafc",
        "topbar_grad": "linear-gradient(135deg, #111827 0%, #0f172a 100%)",
        "pill_bg": "#1e293b",
        "pill_text": "#e2e8f0",
        "live_bg": "#064e3b",
        "live_border": "#065f46",
        "live_text": "#6ee7b7",
        "cached_bg": "#451a03",
        "cached_border": "#92400e",
        "cached_text": "#fcd34d",
        "exp_bg": "#172554",
        "exp_border": "#1e40af",
        "exp_text": "#93c5fd",
        "dte_bg": "#1e3a8a",
        "dte_text": "#bfdbfe",
        "ce_bg": "#064e3b",
        "ce_border": "#059669",
        "ce_text": "#6ee7b7",
        "ce_accent": "#10b981",
        "ce_grad": "linear-gradient(90deg, rgba(16, 185, 129, 0.22) 0%, rgba(16, 185, 129, 0.06) 48%, #111827 100%)",
        "pe_bg": "#7f1d1d",
        "pe_border": "#dc2626",
        "pe_text": "#fca5a5",
        "pe_accent": "#ef4444",
        "pe_grad": "linear-gradient(90deg, rgba(239, 68, 68, 0.22) 0%, rgba(239, 68, 68, 0.06) 48%, #111827 100%)",
        "spot_bg": "#172554",
        "spot_border": "#2563eb",
        "spot_text": "#93c5fd",
        "spot_accent": "#3b82f6",
        "spot_grad": "linear-gradient(90deg, rgba(59, 130, 246, 0.22) 0%, rgba(59, 130, 246, 0.06) 48%, #111827 100%)",
        "kpi_green": "#34d399",
        "kpi_blue": "#38bdf8",
    },
}

def get_active_theme_mode():
    """Read Streamlit's active Light/Dark theme from st.context.theme."""
    try:
        st_theme = getattr(getattr(st.context, "theme", None), "type", None)
    except Exception:
        st_theme = None
    return st_theme if st_theme in ("light", "dark") else "light"

def inject_theme_css(theme_mode):
    """Style custom header, KPI, and badge components to match Streamlit's active theme."""
    t = THEMES.get(theme_mode, THEMES["light"])
    ready_badge_svg = (
        "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E"
        "%3Cdefs%3E%3ClinearGradient id='g' x1='0%25' y1='0%25' x2='100%25' y2='100%25'%3E"
        "%3Cstop offset='0%25' stop-color='%2334d399'/%3E%3Cstop offset='100%25' stop-color='%23059669'/%3E"
        "%3C/linearGradient%3E%3C/defs%3E"
        "%3Cpath fill='url(%23g)' d='M23 12l-2.44-2.79.34-3.69-3.61-.82-1.89-3.2L12 2.96 8.6 1.5 "
        "6.71 4.69 3.1 5.5l.34 3.7L1 12l2.44 2.79-.34 3.7 3.61.82 1.89 3.2L12 21.04l3.4 1.46 "
        "1.89-3.2 3.61-.82-.34-3.69L23 12z'/%3E"
        "%3Cpath fill='none' stroke='%23ffffff' stroke-width='2.4' stroke-linecap='round' "
        "stroke-linejoin='round' d='M8.6 12.3l2.3 2.3 4.8-5'/%3E%3C/svg%3E"
    )
    badge_selectors = []
    if os.path.exists(FILES['Ref_Bhavcopy']):
        badge_selectors.append(".st-key-chk_ctrl_options_uploads label p")
    if os.path.exists(FILES['CM_Bhavcopy']):
        badge_selectors.append(".st-key-chk_ctrl_spot_uploads label p")
    ready_badge_css = ""
    if badge_selectors:
        p_sel = ", ".join(badge_selectors)
        after_sel = ", ".join(f"{s}::after" for s in badge_selectors)
        ready_badge_css = (
            f"{p_sel} {{ display: inline-flex !important; align-items: center !important; gap: 7px !important; }}\n"
            f"{after_sel} {{ content: ''; display: inline-block; width: 18px; height: 18px; flex-shrink: 0; "
            f"background-image: url(\"{ready_badge_svg}\"); background-size: contain; background-repeat: no-repeat; "
            f"filter: drop-shadow(0 1px 4px rgba(16, 185, 129, 0.45)); }}"
        )
    st.markdown(f"""
<style>
    hr {{
        margin-top: 0.45em !important;
        margin-bottom: 0.45em !important;
    }}
    .stApp, [data-testid="stAppViewContainer"], header[data-testid="stHeader"] {{
        opacity: 1 !important;
        transition: none !important;
    }}
    .block-container {{
        padding-top: 2.2rem !important;
        padding-bottom: 1.0rem !important;
        max-width: 100% !important;
    }}
    header[data-testid="stHeader"] {{
        background-color: transparent !important;
        z-index: 99 !important;
    }}
    h3 {{ font-size: 1.02rem !important; }}
    div[data-testid="stButton"] > button,
    div[data-testid="stDownloadButton"] > button {{
        border-radius: 8px !important;
        font-weight: 600 !important;
    }}
    div[data-testid="stDataFrame"] {{
        font-weight: 600 !important;
        border-radius: 10px;
    }}
    /* Hide Streamlit's built-in dataframe Download as CSV icon (replaced by CE/PE timestamped download buttons) */
    div[data-testid="stElementToolbarButton"]:has(button[aria-label="Download as CSV"]),
    button[aria-label="Download as CSV"] {{
        display: none !important;
    }}

    /* Docked Right Filter Sidebar (Mirrors Streamlit's left sidebar) */
    .st-key-right_filter_sidebar {{
        position: fixed !important;
        top: 0 !important;
        right: 0 !important;
        width: 310px !important;
        height: 100vh !important;
        overflow-y: auto !important;
        z-index: 998 !important;
        background-color: {t['sidebar_bg']} !important;
        border-left: 1px solid {t['border']} !important;
        padding: 3.4rem 1rem 1.5rem 1rem !important;
        box-shadow: -4px 0 18px rgba(15, 23, 42, 0.08) !important;
        transition: transform 0.2s ease, opacity 0.2s ease !important;
    }}
    body:has(#of-filter-toggle-cb:checked) .st-key-right_filter_sidebar {{
        transform: translateX(100%) !important;
        opacity: 0 !important;
        pointer-events: none !important;
    }}
    @media (min-width: 992px) {{
        body:not(:has(#of-filter-toggle-cb:checked)):has(.st-key-right_filter_sidebar) .block-container {{
            padding-right: 330px !important;
        }}
        body:has(#of-filter-toggle-cb:checked):has(.st-key-right_filter_sidebar) .block-container {{
            padding-right: 3.5rem !important;
        }}
    }}
    .of-sidebar-arrow-btn {{
        background: transparent;
        border: none;
        border-radius: 0.5rem;
        padding: 0.25rem;
        width: 2.25rem;
        height: 2.25rem;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        color: {t['muted']};
        cursor: pointer;
        transition: background-color 0.15s ease, color 0.15s ease;
    }}
    .of-sidebar-arrow-btn:hover {{
        background: rgba(151, 166, 195, 0.18);
        color: {t['text']};
    }}
    .of-material-icon {{
        font-family: "Material Symbols Rounded";
        font-weight: 400;
        font-style: normal;
        font-size: 1.5rem;
        line-height: 1;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        user-select: none;
        -webkit-font-smoothing: antialiased;
    }}
    .of-filter-expand-btn {{
        position: fixed !important;
        top: 3.35rem !important;
        right: 0.75rem !important;
        z-index: 998 !important;
    }}
    body:not(:has(#of-filter-toggle-cb:checked)) .of-filter-expand-btn {{
        display: none !important;
    }}
    body:has(#of-filter-toggle-cb:checked) .of-filter-expand-btn {{
        display: inline-flex !important;
    }}

    /* Top Header Card */
    .of-topbar {{
        background: {t['topbar_grad']};
        border: 1px solid {t['border']};
        border-radius: 14px;
        padding: 13px 18px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 12px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
        margin-bottom: 0.75rem;
    }}
    .of-brand {{
        display: flex;
        align-items: center;
        gap: 14px;
    }}
    .of-title {{
        margin: 0;
        color: {t['text']};
        font-size: 1.5rem;
        font-weight: 700;
        line-height: 1.2;
        letter-spacing: -0.02em;
    }}
    .of-subtitle {{
        color: {t['muted']};
        font-size: 0.8rem;
        font-weight: 500;
        margin-top: 2px;
    }}
    .of-badges {{
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
        margin-left: auto;
    }}
    .of-pill {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.81rem;
        font-weight: 600;
        border: 1px solid {t['border']};
        background: {t['pill_bg']};
        color: {t['pill_text']};
        white-space: nowrap;
    }}
    .of-pill-live {{
        background: {t['live_bg']};
        border-color: {t['live_border']};
        color: {t['live_text']};
    }}
    .of-pill-cached {{
        background: {t['cached_bg']};
        border-color: {t['cached_border']};
        color: {t['cached_text']};
    }}
    .of-pill-expiry {{
        background: {t['exp_bg']};
        border-color: {t['exp_border']};
        color: {t['exp_text']};
    }}
    .of-dte-chip {{
        background: {t['dte_bg']};
        color: {t['dte_text']};
        padding: 1px 7px;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 700;
    }}
    .of-dot {{
        width: 8px;
        height: 8px;
        border-radius: 50%;
        display: inline-block;
    }}
    .of-dot-live {{
        background: #10b981;
        box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7);
        animation: ofPulse 2s infinite;
    }}
    .of-dot-cached {{
        background: #f59e0b;
    }}
    @keyframes ofPulse {{
        0% {{ box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }}
        70% {{ box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }}
        100% {{ box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }}
    }}

    /* Segment Underline Tabs + Active Filter Summary Chips */
    .st-key-active_segment_ctrl {{
        width: 100% !important;
        margin-top: -0.25rem !important;
        margin-bottom: -0.4rem !important;
    }}
    .st-key-active_segment_ctrl [data-testid="stRadio"],
    .st-key-active_segment_ctrl [data-testid="stRadio"] > div {{
        width: 100% !important;
    }}
    .st-key-active_segment_ctrl [data-testid="stWidgetLabel"] {{
        display: none !important;
    }}
    .st-key-active_segment_ctrl div[role="radiogroup"] {{
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        gap: 1.5rem !important;
        width: 100% !important;
        border-bottom: 1px solid {t['border']} !important;
        padding: 0 !important;
        margin: 0 !important;
    }}
    .st-key-active_segment_ctrl label[data-testid="stRadioOption"] {{
        background: transparent !important;
        border: none !important;
        border-bottom: 2px solid transparent !important;
        border-radius: 0 !important;
        padding: 0.42rem 0.15rem !important;
        margin: 0 0 -1px 0 !important;
        cursor: pointer !important;
        color: {t['muted']} !important;
        transition: color 0.15s ease, border-color 0.15s ease !important;
    }}
    .st-key-active_segment_ctrl label[data-testid="stRadioOption"] > div > div:first-child {{
        display: none !important;
    }}
    .st-key-active_segment_ctrl label[data-testid="stRadioOption"]:hover {{
        color: {t['text']} !important;
    }}
    .st-key-active_segment_ctrl label[data-testid="stRadioOption"][data-selected="true"] {{
        color: #ff4b4b !important;
        border-bottom: 2px solid #ff4b4b !important;
    }}
    .st-key-active_segment_ctrl label[data-testid="stRadioOption"] p {{
        font-size: 0.94rem !important;
        font-weight: 600 !important;
        margin: 0 !important;
        color: inherit !important;
    }}
    [data-testid="stElementContainer"]:has(.st-key-right_filter_sidebar),
    [data-testid="stElementContainer"]:has(#of-filter-toggle-cb) {{
        height: 0 !important;
        min-height: 0 !important;
        margin: -1rem 0 0 0 !important;
        padding: 0 !important;
        overflow: visible !important;
    }}
    .of-active-bar {{
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 6px;
        min-height: 30px;
    }}
    .of-chip {{
        display: inline-flex;
        align-items: center;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
        background: {t['surface_alt']};
        border: 1px solid {t['border']};
        color: {t['pill_text']};
    }}

    /* KPI Summary Strip */
    .of-kpi-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(155px, 1fr));
        gap: 10px;
        margin: 0.35rem 0 0.8rem 0;
    }}
    .of-kpi-card {{
        background: {t['surface']};
        border: 1px solid {t['border']};
        border-radius: 10px;
        padding: 10px 14px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
    }}
    .of-kpi-label {{
        font-size: 0.71rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: {t['muted']};
        margin-bottom: 3px;
    }}
    .of-kpi-value {{
        font-size: 1.24rem;
        font-weight: 700;
        color: {t['text']};
        line-height: 1.25;
    }}
    .of-kpi-sub {{
        font-size: 0.75rem;
        color: {t['muted']};
        margin-top: 2px;
        font-weight: 500;
    }}

    /* Side Header Badges + Aligned CSV Button Row */
    .st-key-side_hdr_row_ce,
    .st-key-side_hdr_row_pe,
    .st-key-side_hdr_row_spot {{
        display: flex !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        gap: 8px !important;
        margin-bottom: -3px !important;
    }}
    .st-key-side_hdr_row_ce > [data-testid="stElementContainer"]:first-child,
    .st-key-side_hdr_row_pe > [data-testid="stElementContainer"]:first-child,
    .st-key-side_hdr_row_spot > [data-testid="stElementContainer"]:first-child {{
        flex: 1 1 0% !important;
        width: auto !important;
        min-width: 0 !important;
        margin: 0 !important;
    }}
    .st-key-side_hdr_row_ce [data-testid="stMarkdown"],
    .st-key-side_hdr_row_pe [data-testid="stMarkdown"],
    .st-key-side_hdr_row_spot [data-testid="stMarkdown"],
    .st-key-side_hdr_row_ce [data-testid="stMarkdown"] > div,
    .st-key-side_hdr_row_pe [data-testid="stMarkdown"] > div,
    .st-key-side_hdr_row_spot [data-testid="stMarkdown"] > div,
    .st-key-side_hdr_row_ce [data-testid="stMarkdownContainer"],
    .st-key-side_hdr_row_pe [data-testid="stMarkdownContainer"],
    .st-key-side_hdr_row_spot [data-testid="stMarkdownContainer"] {{
        width: 100% !important;
        margin: 0 !important;
        padding: 0 !important;
    }}
    .st-key-side_hdr_row_ce > [data-testid="stElementContainer"]:last-child,
    .st-key-side_hdr_row_pe > [data-testid="stElementContainer"]:last-child,
    .st-key-side_hdr_row_spot > [data-testid="stElementContainer"]:last-child,
    .st-key-side_hdr_row_ce div[data-testid="stDownloadButton"],
    .st-key-side_hdr_row_pe div[data-testid="stDownloadButton"],
    .st-key-side_hdr_row_spot div[data-testid="stDownloadButton"] {{
        flex: 0 0 auto !important;
        width: auto !important;
        margin: 0 !important;
    }}
    .st-key-side_hdr_row_ce div[data-testid="stDownloadButton"] button:not([hidden]),
    .st-key-side_hdr_row_pe div[data-testid="stDownloadButton"] button:not([hidden]),
    .st-key-side_hdr_row_spot div[data-testid="stDownloadButton"] button:not([hidden]) {{
        height: 44px !important;
        min-height: 44px !important;
        padding: 0 14px !important;
        margin: 0 !important;
        border-radius: 10px !important;
        white-space: nowrap !important;
    }}
    .of-side-header {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        width: 100%;
        height: 44px;
        min-height: 44px;
        box-sizing: border-box;
        padding: 0 14px;
        border-radius: 10px;
        margin: 0;
        border: 1px solid {t['border']};
        background: {t['surface']};
    }}
    .of-side-header-ce {{
        background: {t['ce_grad']};
        border-left: 4px solid {t['ce_accent']};
    }}
    .of-side-header-pe {{
        background: {t['pe_grad']};
        border-left: 4px solid {t['pe_accent']};
    }}
    .of-side-header-spot {{
        background: {t['spot_grad']};
        border-left: 4px solid {t['spot_accent']};
    }}
    .of-side-title {{
        display: inline-flex;
        align-items: center;
        gap: 8px;
        font-weight: 700;
        font-size: 0.98rem;
        color: {t['text']};
    }}
    .of-count-ce {{
        background: {t['ce_bg']};
        color: {t['ce_text']};
        border: 1px solid {t['ce_border']};
        padding: 3px 11px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
    }}
    .of-count-pe {{
        background: {t['pe_bg']};
        color: {t['pe_text']};
        border: 1px solid {t['pe_border']};
        padding: 3px 11px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
    }}
    .of-count-spot {{
        background: {t['spot_bg']};
        color: {t['spot_text']};
        border: 1px solid {t['spot_border']};
        padding: 3px 11px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
    }}
    {ready_badge_css}
</style>
""", unsafe_allow_html=True)

# Data Directory
DATA_DIR = 'data'
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

TOKEN_FILE = os.path.join(DATA_DIR, 'token.json')
META_FILE = os.path.join(DATA_DIR, 'meta.json')
LTP_CACHE_FILE = os.path.join(DATA_DIR, 'ltp_cache.json')
REF_HIGH_CACHE_FILE = os.path.join(DATA_DIR, 'ref_high_cache.json')
BHAV_CACHE_DIR = os.path.join(DATA_DIR, 'bhav_cache')
BHAV_CM_CACHE_DIR = os.path.join(DATA_DIR, 'bhav_cache_cm')

NSE_BHAV_URL_TEMPLATE = "https://nsearchives.nseindia.com/content/fo/BhavCopy_NSE_FO_0_0_0_{date_str}_F_0000.csv.zip"
NSE_CM_BHAV_URL_TEMPLATE = "https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{date_str}_F_0000.csv.zip"
NSE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nseindia.com/",
}

# Updated FILES dictionary
FILES = {
    'Ref_Bhavcopy': os.path.join(DATA_DIR, 'ref_bhavcopy.csv'),
    'Strike_Selection': os.path.join(DATA_DIR, 'strike_selection.csv'),
    'Prev_Bhavcopy': os.path.join(DATA_DIR, 'prev_bhavcopy.csv'),
    'CM_Daily_Bhavcopy': os.path.join(DATA_DIR, 'cm_daily_bhavcopy.csv'),
    'CM_Bhavcopy': os.path.join(DATA_DIR, 'cm_bhavcopy.csv'),
    'CM_Prev_Bhavcopy': os.path.join(DATA_DIR, 'cm_prev_bhavcopy.csv'),
}

THEME_MODE = get_active_theme_mode()
THEME = THEMES[THEME_MODE]
inject_theme_css(THEME_MODE)

def render_header(target_exp=None, provider=None, is_live=False, active_segment="Options"):
    """Renders the top header bar with brand, live feed badge, timestamp, and expiry pill."""
    now_str = get_ist_now().strftime('%H:%M:%S')
    if provider:
        if is_live:
            feed_pill = (
                f'<span class="of-pill of-pill-live">'
                f'<span class="of-dot of-dot-live"></span>Live: {provider}</span>'
            )
        else:
            feed_pill = (
                f'<span class="of-pill of-pill-cached">'
                f'<span class="of-dot of-dot-cached"></span>{provider}: EOD / Cached</span>'
            )
    else:
        feed_pill = ''

    time_pill = f'<span class="of-pill">🕒 {now_str} IST</span>'

    subtitle = (
        "NSE F&amp;O Stocks · Spot Breakout &amp; Momentum Screener"
        if active_segment == "Spot"
        else "NSE F&amp;O ATM Breakout &amp; Momentum Screener"
    )
    context_pill_html = ''
    if target_exp is not None:
        exp_date = pd.to_datetime(target_exp).date()
        today = get_ist_now().date()
        days_left = max(0, (exp_date - today).days)
        exp_str = target_exp.strftime('%d-%b-%Y') if hasattr(target_exp, 'strftime') else str(target_exp)
        context_pill_html = (
            f'<span class="of-pill of-pill-expiry">'
            f'<span class="of-dte-chip">{days_left} DTE</span>'
            f'📅 {exp_str}</span>'
        )

    st.markdown(f"""
<div class="of-topbar">
    <div class="of-brand">
        <div>
            <div class="of-title">Option Filter</div>
            <div class="of-subtitle">{subtitle}</div>
        </div>
    </div>
    <div class="of-badges">
        {feed_pill}
        {time_pill}
        {context_pill_html}
    </div>
</div>
""", unsafe_allow_html=True)

def load_meta():
    if os.path.exists(META_FILE):
        try:
            with open(META_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return {}

def save_meta(key, date_str):
    try:
        meta = load_meta()
        meta[key] = date_str
        with open(META_FILE, 'w') as f:
            json.dump(meta, f)
    except:
        pass

def load_ltp_cache():
    if os.path.exists(LTP_CACHE_FILE):
        try:
            with open(LTP_CACHE_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return {}

def save_ltp_cache(new_data):
    try:
        cache = load_ltp_cache()
        cache.update(new_data)
        with open(LTP_CACHE_FILE, 'w') as f:
            json.dump(cache, f)
    except:
        pass

def load_ref_high_cache():
    if os.path.exists(REF_HIGH_CACHE_FILE):
        try:
            with open(REF_HIGH_CACHE_FILE, 'r') as f:
                data = json.load(f)
                today_str = get_ist_now().strftime('%Y-%m-%d')
                if data.get('date') == today_str:
                    return data.get('highs', {})
        except:
            pass
    return {}

def save_ref_high_cache(new_highs):
    try:
        cache = load_ref_high_cache()
        cache.update(new_highs)
        today_str = get_ist_now().strftime('%Y-%m-%d')
        save_data = {
            'date': today_str,
            'highs': cache
        }
        with open(REF_HIGH_CACHE_FILE, 'w') as f:
            json.dump(save_data, f)
    except:
        pass

def extract_date_from_filename(filename):
    match = re.search(r'(\d{8})', filename)
    if match:
        d = match.group(1)
        return f"{d[:4]}-{d[4:6]}-{d[6:]}"
    return None

def extract_csv_from_zip(zip_file):
    try:
        with zipfile.ZipFile(zip_file) as z:
            csv_files = [f for f in z.namelist() if f.lower().endswith('.csv') and not f.startswith('__MACOSX')]
            if not csv_files:
                st.error("No CSV file found in the ZIP archive.")
                return None, None
            
            if len(csv_files) == 1:
                csv_filename = csv_files[0]
                with z.open(csv_filename) as f:
                    d_str = extract_date_from_filename(csv_filename)
                    return f.read(), d_str or csv_filename
            else:
                dfs = []
                dates = []
                for fname in sorted(csv_files):
                    with z.open(fname) as f:
                        try:
                            df_temp = pd.read_csv(f)
                            dfs.append(df_temp)
                            d_str = extract_date_from_filename(fname)
                            if d_str:
                                dates.append(d_str)
                        except Exception:
                            pass
                
                if not dfs:
                    return None, None
                
                combined_df = pd.concat(dfs, ignore_index=True)
                dates = sorted(list(set(dates)))
                if len(dates) > 1:
                    date_display = f"{', '.join(dates)} ({len(dates)} days)"
                elif len(dates) == 1:
                    date_display = dates[0]
                else:
                    date_display = extract_date_from_filename(getattr(zip_file, 'name', '')) or "Uploaded Data"
                    
                csv_bytes = combined_df.to_csv(index=False).encode('utf-8')
                return csv_bytes, date_display
    except Exception as e:
        st.error(f"Error extracting ZIP file: {e}")
        return None, None

def process_uploaded_files(uploaded_files):
    if not uploaded_files:
        return None, None
        
    if not isinstance(uploaded_files, list):
        uploaded_files = [uploaded_files]
        
    dfs = []
    dates = []
    
    for f in uploaded_files:
        filename = getattr(f, 'name', '').lower()
        if hasattr(f, 'seek'):
            try:
                f.seek(0)
            except Exception:
                pass
                
        if filename.endswith('.zip'):
            csv_bytes, date_display = extract_csv_from_zip(f)
            if csv_bytes:
                try:
                    df_temp = pd.read_csv(io.BytesIO(csv_bytes))
                    dfs.append(df_temp)
                    if date_display:
                        found_dates = re.findall(r'\d{4}-\d{2}-\d{2}', date_display)
                        if found_dates:
                            dates.extend(found_dates)
                        else:
                            d_str = extract_date_from_filename(getattr(f, 'name', ''))
                            if d_str:
                                dates.append(d_str)
                except Exception:
                    pass
        elif filename.endswith('.csv'):
            try:
                content = f.read()
                if content:
                    df_temp = pd.read_csv(io.BytesIO(content))
                    dfs.append(df_temp)
                    d_str = extract_date_from_filename(getattr(f, 'name', ''))
                    if d_str:
                        dates.append(d_str)
                    else:
                        for d_col in ['TradDt', 'Date', 'TRADEDATE', 'TIMESTAMP']:
                            if d_col in df_temp.columns:
                                try:
                                    u_dates = pd.to_datetime(df_temp[d_col]).dt.strftime('%Y-%m-%d').unique().tolist()
                                    dates.extend(u_dates)
                                except Exception:
                                    pass
            except Exception:
                pass

    if not dfs:
        return None, None
        
    combined_df = pd.concat(dfs, ignore_index=True)
    dates = sorted(list(set(dates)))
    if dates:
        if len(dates) > 1:
            date_display = f"{', '.join(dates)} ({len(dates)} days)"
        else:
            date_display = dates[0]
    else:
        date_display = "Uploaded Data"
        
    csv_bytes = combined_df.to_csv(index=False).encode('utf-8')
    return csv_bytes, date_display

def _extract_single_csv_from_zip_bytes(zip_bytes):
    """Extract the first CSV payload from an NSE Bhavcopy ZIP archive."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        csv_files = [f for f in z.namelist() if f.lower().endswith('.csv') and not f.startswith('__MACOSX')]
        if not csv_files:
            return None
        with z.open(csv_files[0]) as f:
            return f.read()

def fetch_nse_bhavcopy_for_date(target_date, session=None, url_template=NSE_BHAV_URL_TEMPLATE, cache_dir=BHAV_CACHE_DIR):
    """Fetch a single trading day's NSE UDiFF Bhavcopy CSV bytes (with local cache)."""
    if isinstance(target_date, datetime):
        target_date = target_date.date()

    date_iso = target_date.strftime('%Y-%m-%d')
    cache_path = os.path.join(cache_dir, f"{date_iso}.csv")
    if os.path.exists(cache_path) and os.path.getsize(cache_path) > 0:
        with open(cache_path, 'rb') as f:
            return f.read(), date_iso

    if target_date.weekday() >= 5:
        return None, None

    url = url_template.format(date_str=target_date.strftime('%Y%m%d'))
    client = session or requests
    try:
        resp = client.get(url, headers=NSE_HEADERS, timeout=20)
        if resp.status_code != 200:
            return None, None
        csv_bytes = _extract_single_csv_from_zip_bytes(resp.content)
        if not csv_bytes:
            return None, None
        os.makedirs(cache_dir, exist_ok=True)
        with open(cache_path, 'wb') as f:
            f.write(csv_bytes)
        return csv_bytes, date_iso
    except Exception:
        return None, None

def find_latest_nse_bhavcopy(start_date, max_lookback_days=14, session=None, url_template=NSE_BHAV_URL_TEMPLATE, cache_dir=BHAV_CACHE_DIR):
    """Walk backwards from start_date to find the latest available NSE Bhavcopy."""
    for offset in range(max_lookback_days):
        candidate = start_date - timedelta(days=offset)
        if candidate.weekday() >= 5:
            continue
        csv_bytes, date_iso = fetch_nse_bhavcopy_for_date(
            candidate, session=session, url_template=url_template, cache_dir=cache_dir
        )
        if csv_bytes:
            return candidate, csv_bytes, date_iso
    return None, None, None

def fetch_nse_bhavcopy_range(start_date, end_date, session=None, url_template=NSE_BHAV_URL_TEMPLATE, cache_dir=BHAV_CACHE_DIR):
    """Fetch and combine NSE UDiFF Bhavcopies across an inclusive date range."""
    if start_date > end_date:
        start_date, end_date = end_date, start_date

    span_days = (end_date - start_date).days
    if span_days > 31:
        return None, None, "Please select a date range of 31 days or fewer."

    own_session = session is None
    sess = session or requests.Session()
    if own_session:
        sess.headers.update(NSE_HEADERS)

    collected = []
    try:
        for offset in range(span_days + 1):
            d = start_date + timedelta(days=offset)
            csv_bytes, date_iso = fetch_nse_bhavcopy_for_date(
                d, session=sess, url_template=url_template, cache_dir=cache_dir
            )
            if csv_bytes:
                collected.append((date_iso, csv_bytes))
    finally:
        if own_session:
            sess.close()

    if not collected:
        return None, None, f"No NSE Bhavcopy files found between {start_date.strftime('%Y-%m-%d')} and {end_date.strftime('%Y-%m-%d')}."

    dfs = [pd.read_csv(io.BytesIO(raw)) for _, raw in collected]
    dates = [label for label, _ in collected]
    combined_df = pd.concat(dfs, ignore_index=True)
    date_display = f"{', '.join(dates)} ({len(dates)} days)" if len(dates) > 1 else dates[0]
    return combined_df.to_csv(index=False).encode('utf-8'), date_display, None

def fetch_single_nse_bhavcopy(target_date, session=None, url_template=NSE_BHAV_URL_TEMPLATE, cache_dir=BHAV_CACHE_DIR):
    """Fetch NSE Bhavcopy for target_date, falling back to latest prior trading day if holiday/weekend."""
    own_session = session is None
    sess = session or requests.Session()
    if own_session:
        sess.headers.update(NSE_HEADERS)

    try:
        found_date, csv_bytes, date_iso = find_latest_nse_bhavcopy(
            target_date, session=sess, url_template=url_template, cache_dir=cache_dir
        )
        return found_date, csv_bytes, date_iso
    finally:
        if own_session:
            sess.close()

def load_api_creds():
    if os.path.exists(TOKEN_FILE):
        try:
            with open(TOKEN_FILE, 'r') as f:
                data = json.load(f)
                if data.get('date') == get_ist_now().strftime('%Y-%m-%d'):
                    if 'token' in data and 'upstox_token' not in data:
                        data['upstox_token'] = data.pop('token')
                    return data
        except:
            pass
    return {}

def save_api_creds(data_dict):
    try:
        data_dict['date'] = get_ist_now().strftime('%Y-%m-%d')
        with open(TOKEN_FILE, 'w') as f:
            json.dump(data_dict, f)
    except:
        pass

# --- CORRECTED DEFINEDGE LOGIN: STEP 1 (Request OTP) ---
def login_definedge_step1(api_token, api_secret):
    try:
        api_token = str(api_token).strip()
        api_secret = str(api_secret).strip()
        step1_url = f"https://signin.definedgesecurities.com/auth/realms/debroking/dsbpkc/login/{api_token}"
        headers1 = {"api_secret": api_secret}
        
        res1 = requests.get(step1_url, headers=headers1, timeout=10)
        if res1.status_code != 200:
            return None, f"Definedge Login Step 1 Failed ({res1.status_code}): {res1.text}"
            
        data1 = res1.json()
        if data1.get("status") == "ERROR":
            return None, f"Definedge Login Step 1 Error: {data1.get('message', res1.text)}"

        otp_token = data1.get("otp_token")
        if otp_token:
            return otp_token, "OTP Sent Successfully."
        else:
            return None, f"Login failed: No otp_token received in Step 1. Response: {res1.text}"
    except Exception as e:
        return None, f"Definedge Step 1 Exception: {str(e)}"

# --- CORRECTED DEFINEDGE LOGIN: STEP 2 (Verify OTP) ---
def login_definedge_step2(api_token, api_secret, otp_token, manual_otp):
    try:
        api_secret = str(api_secret).strip()
        otp_token = str(otp_token).strip()
        otp = str(manual_otp).strip()
        step2_url = "https://signin.definedgesecurities.com/auth/realms/debroking/dsbpkc/token"

        ac = hashlib.sha256(f"{otp_token}{otp}{api_secret}".encode("utf-8")).hexdigest()
        payload2 = {
            "otp_token": otp_token,
            "otp": otp,
            "ac": ac,
        }

        res2 = requests.post(step2_url, json=payload2, timeout=10)
        if res2.status_code != 200:
            return None, f"Definedge Login Step 2 Failed ({res2.status_code}): {res2.text}"
            
        data2 = res2.json()
        if data2.get("status") == "ERROR":
            return None, f"Definedge Login Step 2 Error: {data2.get('message', res2.text)}"

        api_session_key = data2.get("api_session_key")
        if api_session_key:
            session_data = {
                "api_session_key": api_session_key,
                "uid": data2.get("uid", ""),
                "actid": data2.get("actid", ""),
                "susertoken": data2.get("susertoken", ""),
            }
            return session_data, "Success"
        else:
            return None, f"Login successful but no api_session_key found. Response: {res2.text}"
    except Exception as e:
        return None, f"Definedge Step 2 Exception: {str(e)}"

# Constant for NSE JSON
NSE_JSON_PATH = 'NSE.json'
NSE_JSON_URL = "https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz"

def download_nse_json():
    """Download and extract the latest NSE.json from Upstox and record today's IST date."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    response = requests.get(NSE_JSON_URL, headers=headers, stream=True, timeout=30)
    if response.status_code != 200:
        return False, f"Failed to download NSE.json (Status: {response.status_code})"

    with gzip.GzipFile(fileobj=io.BytesIO(response.content)) as gz:
        data = json.load(gz)
    with open(NSE_JSON_PATH, 'w') as f:
        json.dump(data, f)
    save_meta('NSE_JSON', get_ist_now().strftime('%Y-%m-%d'))
    st.cache_data.clear()
    return True, "Successfully updated NSE.json!"

def ensure_fresh_nse_json():
    """Auto-download NSE.json once per IST day when missing or outdated."""
    today_str = get_ist_now().strftime('%Y-%m-%d')
    meta = load_meta()
    if os.path.exists(NSE_JSON_PATH) and (
        meta.get('NSE_JSON') == today_str
        or st.session_state.get('nse_json_checked_date') == today_str
    ):
        return

    try:
        with st.spinner("Updating NSE.json from Upstox..."):
            ok, msg = download_nse_json()
        if ok:
            st.session_state['nse_json_checked_date'] = today_str
        elif os.path.exists(NSE_JSON_PATH):
            st.session_state['nse_json_checked_date'] = today_str
            st.warning(f"{msg}. Using existing NSE.json.")
        else:
            st.error(msg)
    except Exception as e:
        if os.path.exists(NSE_JSON_PATH):
            st.session_state['nse_json_checked_date'] = today_str
            st.warning(f"Error auto-updating NSE.json ({e}). Using existing NSE.json.")
        else:
            st.error(f"Error downloading NSE.json: {e}")

@st.cache_data
def _load_nse_raw():
    if os.path.exists(NSE_JSON_PATH):
        try:
            return pd.read_json(NSE_JSON_PATH)
        except Exception as e:
            st.error(f"Error loading NSE.json: {e}")
            return pd.DataFrame()
    else:
        st.error(f"NSE.json not found at {NSE_JSON_PATH}")
        return pd.DataFrame()

@st.cache_data
def load_nse_json():
    df = _load_nse_raw()
    if df.empty:
        return df
    try:
        if 'segment' in df.columns:
            df = df[df['segment'] == 'NSE_FO'].copy()
        else:
            df = df.copy()
        df['expiry_dt'] = pd.to_datetime(df['expiry'], unit='ms').dt.normalize()
        return df
    except Exception as e:
        st.error(f"Error parsing NSE_FO in NSE.json: {e}")
        return pd.DataFrame()

@st.cache_data
def load_nse_eq_json():
    df = _load_nse_raw()
    if df.empty:
        return df
    try:
        if 'segment' in df.columns:
            df = df[df['segment'] == 'NSE_EQ'].copy()
        else:
            df = df.copy()
        if 'instrument_type' in df.columns:
            df = df[df['instrument_type'] == 'EQ'].copy()
        if 'exchange_token' in df.columns:
            df['exchange_token'] = (
                pd.to_numeric(df['exchange_token'], errors='coerce')
                .fillna(0)
                .astype(int)
                .astype(str)
            )
        return df
    except Exception as e:
        st.error(f"Error parsing NSE_EQ in NSE.json: {e}")
        return pd.DataFrame()

def process_bhavcopy(bhav_file, df_json, target_expiry_index=0, strike_bhav_file=None, prev_bhav_file=None):
    try:
        df_bhav = pd.read_csv(bhav_file)
        
        required_cols = ['FinInstrmTp', 'TckrSymb', 'XpryDt', 'ClsPric', 'StrkPric', 'OptnTp', 'HghPric', 'LwPric', 'LastPric']
        if not all(col in df_bhav.columns for col in required_cols):
            st.error(f"Uploaded file missing required columns: {required_cols}")
            return pd.DataFrame(), None, []

        df_selection = df_bhav
        if strike_bhav_file and os.path.exists(strike_bhav_file):
            try:
                df_strike = pd.read_csv(strike_bhav_file)
                if all(col in df_strike.columns for col in ['FinInstrmTp', 'TckrSymb', 'XpryDt', 'ClsPric', 'StrkPric', 'OptnTp']):
                    df_selection = df_strike
            except Exception:
                pass

        futures = df_selection[df_selection['FinInstrmTp'].isin(['STF', 'IDF'])].copy()
        if futures.empty:
            futures = df_bhav[df_bhav['FinInstrmTp'].isin(['STF', 'IDF'])].copy()
            if futures.empty:
                st.warning("No Futures data found in uploaded file.")
                return pd.DataFrame(), None, []

        futures['XpryDt'] = pd.to_datetime(futures['XpryDt'])
        
        ist_now = get_ist_now()
        today = ist_now.replace(hour=0, minute=0, second=0, microsecond=0).replace(tzinfo=None)
        
        future_expiries = futures[futures['XpryDt'] >= today]
        if not future_expiries.empty:
            futures = future_expiries
        
        if futures.empty:
            st.warning("No expiry dates found in the uploaded file.")
            return pd.DataFrame(), None, []

        futures = futures.sort_values('XpryDt')
        available_expiries = sorted(futures['XpryDt'].unique())
        
        if not available_expiries:
            st.warning("No future expiry dates found in the uploaded file.")
            return pd.DataFrame(), None, []

        if target_expiry_index >= len(available_expiries):
            target_expiry = available_expiries[-1]
        else:
            target_expiry = available_expiries[target_expiry_index]

        near_futures = futures[futures['XpryDt'] == target_expiry].copy()
        near_futures = near_futures[['TckrSymb', 'ClsPric', 'XpryDt']]
        near_futures = near_futures.rename(columns={'ClsPric': 'FuturePrice', 'XpryDt': 'FutureExpiryDate'})

        options_sel = df_selection[df_selection['OptnTp'].isin(['CE', 'PE'])].copy()
        if options_sel.empty:
            options_sel = df_bhav[df_bhav['OptnTp'].isin(['CE', 'PE'])].copy()

        options_sel['XpryDt'] = pd.to_datetime(options_sel['XpryDt'])
        merged_sel = pd.merge(options_sel, near_futures, on='TckrSymb')
        merged_sel = merged_sel[merged_sel['XpryDt'] == merged_sel['FutureExpiryDate']]
        merged_sel['Diff'] = abs(merged_sel['StrkPric'] - merged_sel['FuturePrice'])
        
        best_strikes = merged_sel[['TckrSymb', 'StrkPric', 'Diff']].drop_duplicates()
        best_strikes = best_strikes.sort_values(by=['TckrSymb', 'Diff', 'StrkPric'])
        best_strikes = best_strikes.groupby('TckrSymb').first().reset_index()

        options = df_bhav[df_bhav['OptnTp'].isin(['CE', 'PE'])].copy()
        if options.empty:
            st.warning("No Options data found in uploaded file.")
            return pd.DataFrame(), target_expiry, available_expiries

        options['XpryDt'] = pd.to_datetime(options['XpryDt'])
        merged = pd.merge(options, near_futures, on='TckrSymb')
        merged = merged[merged['XpryDt'] == merged['FutureExpiryDate']]
        
        atm_options = pd.merge(merged, best_strikes[['TckrSymb', 'StrkPric']], on=['TckrSymb', 'StrkPric'])
        atm_rows = atm_options[['TckrSymb', 'XpryDt', 'StrkPric', 'OptnTp', 'FuturePrice', 'ClsPric', 'FinInstrmNm', 'HghPric', 'LwPric', 'LastPric']].copy()
        
        atm_rows['XpryDt'] = atm_rows['XpryDt'].dt.normalize()

        atm_rows = atm_rows.groupby(['TckrSymb', 'XpryDt', 'StrkPric', 'OptnTp'], as_index=False).agg({
            'FuturePrice': 'last',
            'ClsPric': 'last',
            'FinInstrmNm': 'first',
            'HghPric': 'max',
            'LwPric': 'min',
            'LastPric': 'last'
        })

        result = pd.merge(
            atm_rows,
            df_json,
            left_on=['TckrSymb', 'StrkPric', 'OptnTp', 'XpryDt'],
            right_on=['underlying_symbol', 'strike_price', 'instrument_type', 'expiry_dt'],
            how='inner'
        )

        if result.empty and not atm_rows.empty:
            st.error("Data mismatch: Found options in Bhavcopy but couldn't find them in NSE.json. Please update NSE.json via the sidebar.")

        final_cols = [
            'TckrSymb', 'XpryDt', 'StrkPric', 'OptnTp', 
            'FuturePrice', 'ClsPric', 'instrument_key',
            'HghPric', 'LwPric', 'LastPric'
        ]
        if 'lot_size' in result.columns:
            final_cols.append('lot_size')

        final_df = result[final_cols].copy()

        final_df = final_df.rename(columns={
            'TckrSymb': 'Symbol',
            'XpryDt': 'ExpiryDate',
            'StrkPric': 'StrikePrice',
            'OptnTp': 'OptionType',
            'HghPric': 'HighPrice',
            'LwPric': 'LowPrice',
            'LastPric': 'LastPrice',
            'lot_size': 'Lot Size'
        })
        if 'Lot Size' not in final_df.columns:
            final_df['Lot Size'] = 0
        else:
            final_df['Lot Size'] = pd.to_numeric(final_df['Lot Size'], errors='coerce').fillna(0).astype(int)

        # --- Merge Previous Day Bhavcopy for %P ---
        if prev_bhav_file and os.path.exists(prev_bhav_file):
            try:
                df_prev = pd.read_csv(prev_bhav_file)
                opts_prev = df_prev[df_prev['OptnTp'].isin(['CE', 'PE'])].copy()
                opts_prev['XpryDt'] = pd.to_datetime(opts_prev['XpryDt']).dt.normalize()
                opts_prev = opts_prev[['TckrSymb', 'XpryDt', 'StrkPric', 'OptnTp', 'ClsPric']]
                opts_prev = opts_prev.rename(columns={'ClsPric': 'PrevClose'})
                opts_prev = opts_prev.drop_duplicates(subset=['TckrSymb', 'XpryDt', 'StrkPric', 'OptnTp'])

                final_df = pd.merge(
                    final_df, 
                    opts_prev,
                    left_on=['Symbol', 'ExpiryDate', 'StrikePrice', 'OptionType'],
                    right_on=['TckrSymb', 'XpryDt', 'StrkPric', 'OptnTp'],
                    how='left'
                )
                final_df = final_df.drop(columns=['TckrSymb', 'XpryDt', 'StrkPric', 'OptnTp'])
                final_df['PrevClose'] = final_df['PrevClose'].fillna(0.0)
            except Exception as e:
                final_df['PrevClose'] = 0.0
        else:
            final_df['PrevClose'] = 0.0

        # Shared strike formatting: remove trailing '.0'
        strike_str = final_df['StrikePrice'].astype(str).str.replace(r'\.0$', '', regex=True)

        # Broker Scrip format (e.g. "BSE SEP 3400 CE")
        month_str = final_df['ExpiryDate'].dt.strftime('%b').str.upper()
        final_df['Broker Scrip'] = (
            final_df['Symbol'] + " " + 
            month_str + " " + 
            strike_str + " " + 
            final_df['OptionType']
        )

        # 1. Tradingview Scrip
        formatted_date_tv = final_df['ExpiryDate'].dt.strftime('%y%m%d')
        opt_type_tv = final_df['OptionType'].str[0]
        final_df['Tradingview Scrip'] = final_df['Symbol'] + formatted_date_tv + opt_type_tv + strike_str + ","

        # 2. Trade Point Scrip
        formatted_date_tp = final_df['ExpiryDate'].dt.strftime('%d-%b-%Y')
        final_df['Trade Point Scrip'] = (
            final_df['Symbol'] + " " + 
            formatted_date_tp + " " + 
            final_df['OptionType'] + " " + 
            strike_str
        )

        return final_df, target_expiry, available_expiries

    except Exception as e:
        st.error(f"Error processing Bhavcopy: {e}")
        return pd.DataFrame(), None, []

def process_cm_bhavcopy(cm_bhav_file, df_fo_json, df_eq_json, prev_cm_file=None):
    """Aggregate NSE CM Reference Bhavcopy for H/C/L and merge Previous Day CM Bhavcopy for %P."""
    try:
        df_cm = pd.read_csv(cm_bhav_file)
        required_cols = ['TckrSymb', 'SctySrs', 'ClsPric', 'HghPric', 'LwPric', 'LastPric', 'PrvsClsgPric']
        if not all(col in df_cm.columns for col in required_cols):
            st.error(f"CM Bhavcopy missing required columns: {required_cols}")
            return pd.DataFrame()

        if df_fo_json.empty or df_eq_json.empty:
            return pd.DataFrame()

        fo_symbols = set(df_fo_json['underlying_symbol'].dropna().astype(str).str.strip().unique())
        eq_cm = df_cm[df_cm['SctySrs'].astype(str).str.strip() == 'EQ'].copy()
        eq_cm['TckrSymb'] = eq_cm['TckrSymb'].astype(str).str.strip()
        eq_cm = eq_cm[eq_cm['TckrSymb'].isin(fo_symbols)].copy()
        if eq_cm.empty:
            st.warning("No matching F&O EQ stocks found in CM Bhavcopy.")
            return pd.DataFrame()

        if 'TradDt' in eq_cm.columns:
            eq_cm['_sort_dt'] = pd.to_datetime(eq_cm['TradDt'], errors='coerce')
            eq_cm = eq_cm.sort_values('_sort_dt')

        agg_spec = {
            'HghPric': 'max',
            'LwPric': 'min',
            'ClsPric': 'last',
            'LastPric': 'last',
            'PrvsClsgPric': 'last',
        }
        if 'ISIN' in eq_cm.columns:
            agg_spec['ISIN'] = 'last'

        spot_agg = eq_cm.groupby('TckrSymb', as_index=False).agg(agg_spec)

        eq_master = df_eq_json[['trading_symbol', 'instrument_key', 'exchange_token']].drop_duplicates(subset=['trading_symbol'])
        result = pd.merge(
            spot_agg,
            eq_master,
            left_on='TckrSymb',
            right_on='trading_symbol',
            how='inner',
        )
        if result.empty:
            st.error("Data mismatch: Could not map CM Bhavcopy stocks to NSE_EQ in NSE.json.")
            return pd.DataFrame()

        final_df = result[[
            'TckrSymb', 'ClsPric', 'HghPric', 'LwPric', 'LastPric', 'PrvsClsgPric',
            'instrument_key', 'exchange_token'
        ]].copy()
        final_df = final_df.rename(columns={
            'TckrSymb': 'Symbol',
            'HghPric': 'HighPrice',
            'LwPric': 'LowPrice',
            'LastPric': 'LastPrice',
            'PrvsClsgPric': 'PrevClose',
        })

        # Override PrevClose with dedicated Previous Day CM Bhavcopy ClsPric for %P when provided
        if prev_cm_file and os.path.exists(prev_cm_file):
            try:
                df_cm_prev = pd.read_csv(prev_cm_file)
                if all(c in df_cm_prev.columns for c in ['TckrSymb', 'SctySrs', 'ClsPric']):
                    eq_prev = df_cm_prev[df_cm_prev['SctySrs'].astype(str).str.strip() == 'EQ'].copy()
                    eq_prev['TckrSymb'] = eq_prev['TckrSymb'].astype(str).str.strip()
                    if 'TradDt' in eq_prev.columns:
                        eq_prev['_sort_dt'] = pd.to_datetime(eq_prev['TradDt'], errors='coerce')
                        eq_prev = eq_prev.sort_values('_sort_dt')
                    eq_prev = eq_prev.groupby('TckrSymb', as_index=False)['ClsPric'].last()
                    eq_prev = eq_prev.rename(columns={'ClsPric': '_PrevDayClose'})
                    final_df = pd.merge(final_df, eq_prev, left_on='Symbol', right_on='TckrSymb', how='left')
                    final_df['PrevClose'] = final_df['_PrevDayClose'].fillna(final_df['PrevClose'])
                    final_df = final_df.drop(columns=['TckrSymb', '_PrevDayClose'])
            except Exception:
                pass

        final_df['PrevClose'] = pd.to_numeric(final_df['PrevClose'], errors='coerce').fillna(0.0)
        final_df['definedge_key'] = 'NSE|' + final_df['exchange_token'].astype(str)
        final_df['Tradingview Scrip'] = 'NSE:' + final_df['Symbol'] + ','
        final_df['Trade Point Scrip'] = final_df['Symbol'] + '-EQ'
        final_df['Broker Scrip'] = final_df['Symbol'] + ' EQ'
        return final_df
    except Exception as e:
        st.error(f"Error processing CM Bhavcopy: {e}")
        return pd.DataFrame()

ALICEBLUE_BASE_URL = "https://a3.aliceblueonline.com"
ALICEBLUE_LOGIN_URL_TEMPLATE = "https://ant.aliceblueonline.com/?appcode={app_code}"

def get_aliceblue_login_url(app_code):
    return ALICEBLUE_LOGIN_URL_TEMPLATE.format(app_code=str(app_code).strip())

def login_aliceblue_get_session(user_id, auth_code, api_secret):
    """Exchange AliceBlue (userId, authCode, apiSecret) for Bearer userSession JWT."""
    try:
        uid = str(user_id).strip()
        acode = str(auth_code).strip()
        secret = str(api_secret).strip()
        if not (uid and acode and secret):
            return None, "Please enter User ID, Auth Code, and API Secret."

        checksum = hashlib.sha256(f"{uid}{acode}{secret}".encode("utf-8")).hexdigest()
        url = f"{ALICEBLUE_BASE_URL}/open-api/od/v1/vendor/getUserDetails"
        res = requests.post(url, json={"checkSum": checksum}, timeout=12)
        if res.status_code != 200:
            return None, f"AliceBlue Login Failed ({res.status_code}): {res.text}"
        data = res.json()
        stat = str(data.get("stat", "")).lower()
        if stat not in ("ok", "success") and not data.get("userSession"):
            return None, f"AliceBlue Login Error: {data.get('emsg', data.get('message', res.text))}"

        user_session = data.get("userSession", "")
        if user_session:
            return {
                "user_session": user_session,
                "client_id": str(data.get("clientId", uid)),
            }, "Success"
        return None, f"No userSession returned. Response: {res.text}"
    except Exception as e:
        return None, f"AliceBlue Login Exception: {e}"

def _parse_aliceblue_callback(raw_url_or_code):
    """Extract (auth_code, user_id) from a redirected AliceBlue URL or query string."""
    txt = str(raw_url_or_code or "").strip()
    if not txt:
        return "", ""
    if "authCode=" in txt or "authcode=" in txt:
        qs = parse_qs(urlparse(txt).query if "://" in txt else txt.lstrip("?"))
        q_low = {k.lower(): v for k, v in qs.items()}
        ac = (q_low.get("authcode") or [""])[0].strip()
        uid = (q_low.get("userid") or [""])[0].strip()
        return ac, uid
    return txt, ""

def _normalize_broker_token_key(k, key_map=None):
    """Normalize an instrument_key via optional key_map to 'NFO|<token>' or 'NSE|<token>'."""
    target = (key_map.get(k) if key_map else None) or k
    if "|" in target:
        exch_str, token_str = target.split("|", 1)
        if exch_str in ("NSE_FO", "NFO"):
            exch = "NFO"
        elif exch_str.startswith("NSE"):
            exch = "NSE"
        else:
            exch = exch_str
        return f"{exch}|{token_str.strip()}"
    return f"NSE|{target.strip()}"

def fetch_ltp_aliceblue(instrument_keys, user_session, key_map=None):
    """Batch LTP snapshot via AliceBlue POST /ChartAPIService/chart/get/multi/ohlc."""
    if not user_session or not instrument_keys:
        return {}

    url = f"{ALICEBLUE_BASE_URL}/open-api/od/ChartAPIService/chart/get/multi/ohlc"
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {user_session}",
    }

    orig_lookup = {}
    payload_items = []
    for k in instrument_keys:
        norm = _normalize_broker_token_key(k, key_map=key_map)
        exch, tok = norm.split("|", 1)
        if not tok:
            continue
        orig_lookup[(exch, tok)] = k
        payload_items.append({"exchange": exch, "token": tok})

    results = {}
    session = requests.Session()
    try:
        for i in range(0, len(payload_items), 50):
            chunk = payload_items[i : i + 50]
            try:
                res = session.post(url, headers=headers, json=chunk, timeout=10)
                if res.status_code != 200:
                    continue
                data = res.json()
                items = data.get("data", []) if isinstance(data, dict) else []
                for item in items:
                    exch = str(item.get("exchange", "NSE")).strip()
                    tok = str(item.get("tk", item.get("token", ""))).strip()
                    raw_ltp = item.get("ltp", item.get("lp", 0.0))
                    try:
                        price = float(raw_ltp or 0.0)
                    except (TypeError, ValueError):
                        price = 0.0
                    if price > 0:
                        orig_k = orig_lookup.get((exch, tok))
                        if orig_k:
                            results[orig_k] = price
            except Exception:
                pass
    finally:
        session.close()
    return results

def fetch_ltp_definedge_ws(instrument_keys, ws_creds, key_map=None):
    """Fetch initial LTP snapshot for Definedge instruments in one WebSocket session."""
    if not ws_creds:
        return {}, set()
    uid = str(ws_creds.get("uid", "")).strip()
    actid = str(ws_creds.get("actid", "")).strip()
    susertoken = str(ws_creds.get("susertoken", "")).strip()
    if not (uid and actid and susertoken):
        return {}, set()

    try:
        from websockets.sync.client import connect as ws_connect
    except ImportError:
        return {}, set()

    ws_to_orig = {}
    for k in instrument_keys:
        ws_to_orig[_normalize_broker_token_key(k, key_map=key_map)] = k

    results = {}
    acked = set()
    ws_url = "wss://trade.definedgesecurities.com/NorenWSTRTP/"

    try:
        with ws_connect(ws_url, open_timeout=5, close_timeout=2) as ws:
            ws.send(json.dumps({
                "t": "c",
                "uid": uid,
                "actid": actid,
                "source": "TRTP",
                "susertoken": susertoken,
            }))

            ck_raw = ws.recv(timeout=5)
            ck_msg = json.loads(ck_raw)
            if ck_msg.get("t") != "ck" or ck_msg.get("s") != "OK":
                return {}, set()

            ws_keys = list(ws_to_orig.keys())
            chunk_size = 100
            for i in range(0, len(ws_keys), chunk_size):
                chunk = ws_keys[i:i + chunk_size]
                ws.send(json.dumps({"t": "t", "k": "#".join(chunk)}))

            deadline = time.monotonic() + 5.0
            while len(acked) < len(ws_to_orig) and time.monotonic() < deadline:
                remaining_time = max(0.05, min(0.5, deadline - time.monotonic()))
                try:
                    raw_msg = ws.recv(timeout=remaining_time)
                except TimeoutError:
                    if acked:
                        break
                    continue

                msg = json.loads(raw_msg)
                if msg.get("t") in ("tk", "tf"):
                    exch = msg.get("e", "")
                    tk = str(msg.get("tk", ""))
                    orig_key = ws_to_orig.get(f"{exch}|{tk}")
                    if orig_key:
                        acked.add(orig_key)
                        for price_field in ("lp", "ltp"):
                            raw_price = msg.get(price_field)
                            if raw_price is not None:
                                try:
                                    price = float(raw_price)
                                    if price > 0:
                                        results[orig_key] = price
                                    break
                                except (TypeError, ValueError):
                                    pass
    except Exception:
        pass

    return results, acked

def fetch_ltp(instrument_keys, access_token, provider="Upstox", client_id="", ws_creds=None, key_map=None):
    if not access_token or not instrument_keys:
        return {}
    
    results = {}
    
    if provider == "Upstox":
        chunk_size = 500
        url = "https://api.upstox.com/v2/market-quote/ltp"
        headers = {
            'Accept': 'application/json',
            'Authorization': f'Bearer {access_token}'
        }
        
        for i in range(0, len(instrument_keys), chunk_size):
            chunk = instrument_keys[i:i + chunk_size]
            params = {'instrument_key': ','.join(chunk)}
            
            try:
                res = requests.get(url, headers=headers, params=params, timeout=5)
                if res.status_code == 200:
                    data = res.json()
                    if data.get('status') == 'success':
                        for k, v in data.get('data', {}).items():
                            price = float(v.get('last_price', 0.0))
                            clean_k = k.replace(':', '|')
                            results[clean_k] = price
                            token = v.get('instrument_token')
                            if token:
                                clean_token = token.replace(':', '|')
                                results[clean_token] = price
            except Exception:
                pass
                
    if provider == "AliceBlue":
        return fetch_ltp_aliceblue(instrument_keys, access_token, key_map=key_map)

    if provider == "Definedge":
        results, acked = fetch_ltp_definedge_ws(instrument_keys, ws_creds, key_map=key_map)
        remaining_keys = [k for k in instrument_keys if k not in acked]

        if remaining_keys:
            url_base = "https://integrate.definedgesecurities.com/dart/v1/quotes"
            session = requests.Session()
            adapter = HTTPAdapter(pool_connections=25, pool_maxsize=25)
            session.mount("https://", adapter)
            session.headers.update({
                'Authorization': access_token,
                'Content-Type': 'application/json'
            })

            def fetch_single(k):
                try:
                    exch, token_str = _normalize_broker_token_key(k, key_map=key_map).split("|", 1)

                    url = f"{url_base}/{exch}/{token_str}"
                    res = session.get(url, timeout=5)
                    if res.status_code == 200:
                        data = res.json()
                        if isinstance(data, dict) and data.get('status') == 'ERROR':
                            return k, 0.0

                        def find_price(obj):
                            if isinstance(obj, dict):
                                for k_obj, v_obj in obj.items():
                                    if str(k_obj).lower() in ['ltp', 'lp', 'last_price', 'lastprice', 'lasttradedprice']:
                                        try: return float(v_obj)
                                        except: pass
                                for v_obj in obj.values():
                                    p = find_price(v_obj)
                                    if p: return p
                            return None

                        price = find_price(data)
                        if price:
                            return k, price
                except Exception:
                    pass
                return k, 0.0

            with concurrent.futures.ThreadPoolExecutor(max_workers=25) as executor:
                futures_res = [executor.submit(fetch_single, key) for key in remaining_keys]
                for f in concurrent.futures.as_completed(futures_res):
                    k, price = f.result()
                    if price > 0:
                        results[k] = price

    return results

DEFAULT_FILTERS = {
    "search": "",
    "filter_metric": "%C",
    "min_pct": "",
    "max_pct": "",
    "min_strike": "1000",
    "max_lot": "300",
    "chk_ltp_abv": True,
    "ltp_abv_val": 1500.0,
    "inside": "All",
    "diff_mode": "C - L",
    "sort_by": "%P",
    "color": "On",
    "layout": "↔️ Split",
    "chk_tv": True,
    "chk_tp": True,
    "chk_broker": True,
}

ZONE_KPI_SPECS = [
    ("abv H", "Above H"),
    ("abv C", "Above C"),
    ("abv M", "Above M"),
    ("abv L", "Above L"),
    ("H - C", "Between C &amp; H"),
    ("H - M", "Between M &amp; H"),
    ("H - L", "Between L &amp; H"),
    ("C - M", "Between C &amp; M"),
    ("C - L", "Between L &amp; C"),
    ("M - L", "Between L &amp; M"),
    ("blw H", "Below H"),
    ("blw C", "Below C"),
    ("blw M", "Below M"),
    ("blw L", "Below L"),
]

def _get_zone_mask(df, zone_name):
    """Return boolean mask matching a Zone filter condition on ltp vs H/C/M/L."""
    if zone_name.startswith("abv "):
        col = zone_name.split(" ", 1)[1]
        return df['ltp'] > df[col]
    if zone_name.startswith("blw "):
        col = zone_name.split(" ", 1)[1]
        return df['ltp'] < df[col]
    if " - " in zone_name:
        a, b = zone_name.split(" - ", 1)
        if zone_name in ("C - L", "M - L"):
            return (df['ltp'] < df[a]) & (df['ltp'] >= df[b])
        lo = df[[a, b]].min(axis=1)
        hi = df[[a, b]].max(axis=1)
        return (df['ltp'] >= lo) & (df['ltp'] <= hi)
    return pd.Series(True, index=df.index)

def _render_side_section(title_html, opt_type, count_cls, df_side, display_cols, color_hcl_fn, color_p_fn, color_m_fn, format_dict, theme):
    """Render a CE, PE, or Spot header card with timestamped CSV download button and table."""
    dl_timestamp = get_ist_now().strftime('%Y-%m-%d_%H-%M-%S')
    file_name = f"{opt_type}_{dl_timestamp}.csv"
    csv_bytes = df_side[display_cols].to_csv(index=True).encode('utf-8') if not df_side.empty else b""

    side_cls = f"of-side-header of-side-header-{opt_type.lower()}"
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"side_hdr_row_{opt_type.lower()}"):
        st.markdown(
            f'<div class="{side_cls}">'
            f'<span class="of-side-title">{title_html}</span>'
            f'<span class="{count_cls}">{len(df_side)} rows</span></div>',
            unsafe_allow_html=True,
            width="stretch",
        )
        st.download_button(
            "📥 CSV",
            data=csv_bytes,
            file_name=file_name,
            mime="text/csv",
            key=f"download_{opt_type.lower()}_csv_btn",
            disabled=df_side.empty,
            help=f"Download as {file_name}",
        )
    _render_option_table(df_side, display_cols, color_hcl_fn, color_p_fn, color_m_fn, format_dict, theme)

def _render_option_table(df_side, display_cols, color_hcl_fn, color_p_fn, color_m_fn, format_dict, theme):
    """Render a styled HTML table with TradingView right-click Open Chart & Copy Ticker menu."""
    if df_side.empty:
        st.info("No matching rows for the current filters.")
        return

    disp = df_side[display_cols].copy()
    cols = list(disp.columns)
    num_cols = {c for c in ("StrikePrice", "Lot Size", "ltp", "%P", "H", "%H", "C", "%C", "M", "%M", "L", "%L", "Diff") if c in cols}

    # Build per-cell CSS strings matching color_hcl_fn, color_p_fn, color_m_fn
    style_cols = {c: [""] * len(disp) for c in cols}
    for pct_col in ("%H", "%C", "%M", "%L"):
        if pct_col in cols:
            style_cols[pct_col] = list(color_hcl_fn(disp[pct_col]))
    if "%P" in cols:
        style_cols["%P"] = list(color_p_fn(disp["%P"]))
    m_df = color_m_fn(disp)
    if isinstance(m_df, pd.DataFrame) and "M" in m_df.columns and "M" in cols:
        m_styles = m_df["M"].tolist()
        for idx_i, css_val in enumerate(m_styles):
            if css_val:
                style_cols["M"][idx_i] = css_val

    def _esc(val):
        return html_lib.escape("" if val is None else str(val))

    def _fmt_cell(col, val):
        if val is None or (isinstance(val, float) and math.isnan(val)):
            return ""
        fmt_spec = format_dict.get(col)
        if fmt_spec:
            try:
                if fmt_spec == "{:d}":
                    return f"{int(round(float(val)))}"
                return fmt_spec.format(float(val))
            except (TypeError, ValueError):
                pass
        return str(val)

    def _sort_val(col, val):
        if val is None or (isinstance(val, float) and math.isnan(val)):
            return ""
        if col in num_cols:
            try:
                return float(val)
            except (TypeError, ValueError):
                return ""
        return str(val)

    thead_cells = ['<th data-col="0" data-type="num">Sr.</th>']
    for ci, col in enumerate(cols, start=1):
        dtype = "num" if col in num_cols else "str"
        thead_cells.append(f'<th data-col="{ci}" data-type="{dtype}">{_esc(col)}</th>')

    records = disp.to_dict("records")
    sr_indices = disp.index.tolist()
    body_rows = []
    for row_i, (sr_idx, row_vals) in enumerate(zip(sr_indices, records)):
        tds = [f'<td class="td-sr" data-val="{sr_idx}">{sr_idx}</td>']
        for col in cols:
            raw_v = row_vals[col]
            txt = _esc(_fmt_cell(col, raw_v))
            sv = _esc(_sort_val(col, raw_v))
            st_css = style_cols[col][row_i]
            style_attr = f' style="{_esc(st_css)}"' if st_css else ""
            if col == "Tradingview Scrip":
                tv_clean = str(raw_v or "").strip().rstrip(",").strip()
                tv_attr = f' data-tv="{_esc(tv_clean)}"' if tv_clean else ""
                tds.append(
                    f'<td class="td-tv" data-val="{sv}"{tv_attr} '
                    f'title="Right-click for TradingView Open Chart / Copy"{style_attr}>{txt}</td>'
                )
            elif col in num_cols:
                tds.append(f'<td class="td-num" data-val="{sv}"{style_attr}>{txt}</td>')
            else:
                tds.append(f'<td data-val="{sv}"{style_attr}>{txt}</td>')
        body_rows.append("<tr>" + "".join(tds) + "</tr>")

    is_dark = (THEME_MODE == "dark")
    t = theme
    hdr_bg = "#1e293b" if is_dark else "#f8fafc"
    menu_bg = "#0f172a" if is_dark else "#ffffff"
    row_hover = "rgba(148,163,184,0.12)" if is_dark else "rgba(15,23,42,0.04)"
    sel_bg = "rgba(56, 189, 248, 0.24)" if is_dark else "rgba(37, 99, 235, 0.16)"
    anchor_col = "#38bdf8" if is_dark else "#2563eb"
    toast_bg = "#0ea5e9" if is_dark else "#1d4ed8"
    tbl_max_h = min(1150, max(280, 44 + len(disp) * 35))
    iframe_h = tbl_max_h + 10

    html_doc = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0;
    background: transparent;
    color: {t['text']};
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    font-size: 14px;
  }}
  .wrap {{
    width: 100%;
    max-height: {tbl_max_h}px;
    overflow: auto;
    border: 1px solid {t['border']};
    border-radius: 10px;
    background: {t['surface']};
  }}
  table.of-tbl {{ width: 100%; border-collapse: collapse; table-layout: auto; }}
  table.of-tbl thead th {{
    position: sticky; top: 0; z-index: 5;
    background: {hdr_bg}; color: {t['text']};
    font-weight: 700; font-size: 13px;
    padding: 8px 10px;
    border-bottom: 1px solid {t['border']};
    border-right: 1px solid {t['border']};
    text-align: center; white-space: nowrap;
    cursor: pointer; user-select: none;
  }}
  table.of-tbl thead th:last-child, table.of-tbl tbody td:last-child {{ border-right: none; }}
  table.of-tbl tbody td {{
    padding: 6px 9px;
    border-bottom: 1px solid {t['border']};
    border-right: 1px solid {t['border']};
    text-align: center; font-weight: 600; font-size: 14px;
    white-space: nowrap; height: 34px;
    cursor: default; user-select: none; -webkit-user-select: none;
  }}
  table.of-tbl tbody tr:last-child td {{ border-bottom: none; }}
  table.of-tbl tbody tr:hover td {{ box-shadow: inset 0 0 0 9999px {row_hover}; }}
  table.of-tbl tbody td.cell-sel {{ box-shadow: inset 0 0 0 9999px {sel_bg} !important; }}
  table.of-tbl tbody td.cell-anchor {{ outline: 2px solid {anchor_col}; outline-offset: -2px; }}
  table.of-tbl tbody td.td-sr {{ opacity: 0.65; font-size: 12.5px; width: 38px; font-variant-numeric: tabular-nums; }}
  table.of-tbl tbody td.td-num {{ font-variant-numeric: tabular-nums; }}
  table.of-tbl tbody td.td-tv {{ cursor: context-menu; }}
  th.sort-asc::after {{ content: " ▲"; font-size: 10px; opacity: 0.7; }}
  th.sort-desc::after {{ content: " ▼"; font-size: 10px; opacity: 0.7; }}
  #copy-toast {{
    position: fixed; bottom: 12px; right: 14px; z-index: 10000; display: none;
    background: {toast_bg}; color: #fff; font-size: 12px; font-weight: 700;
    padding: 5px 10px; border-radius: 6px; box-shadow: 0 6px 18px rgba(0,0,0,0.22);
    pointer-events: none;
  }}
  #tv-ctx-menu {{
    position: fixed;
    display: none;
    z-index: 10050;
    min-width: 196px;
    background: {menu_bg};
    color: {t['text']};
    border: 1px solid {t['border']};
    border-radius: 8px;
    box-shadow: {"0 14px 36px rgba(0,0,0,0.55)" if is_dark else "0 12px 32px rgba(15,23,42,0.18)"};
    padding: 5px;
    font-size: 12px;
  }}
  #tv-ctx-menu .ctx-hdr {{
    padding: 4px 8px 6px;
    margin-bottom: 3px;
    border-bottom: 1px solid {t['border']};
    font-weight: 800;
    font-size: 11px;
    opacity: 0.8;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  #tv-ctx-menu a, #tv-ctx-menu button {{
    display: flex;
    align-items: center;
    gap: 7px;
    width: 100%;
    padding: 6px 8px;
    border: none;
    border-radius: 5px;
    background: transparent;
    color: {t['text']};
    text-decoration: none;
    font-family: inherit;
    font-size: 12px;
    font-weight: 600;
    text-align: left;
    cursor: pointer;
  }}
  #tv-ctx-menu a:hover, #tv-ctx-menu button:hover {{
    background: {"rgba(56,189,248,0.18)" if is_dark else "rgba(37,99,235,0.10)"};
  }}
</style>
</head>
<body>
<div class="wrap">
  <table class="of-tbl" id="oftbl">
    <thead><tr>{"".join(thead_cells)}</tr></thead>
    <tbody>{"".join(body_rows)}</tbody>
  </table>
</div>
<div id="tv-ctx-menu"></div>
<div id="copy-toast"></div>
<script>
(function() {{
  const tbl = document.getElementById("oftbl");
  const tbody = tbl.querySelector("tbody");
  const toast = document.getElementById("copy-toast");
  const ctxMenu = document.getElementById("tv-ctx-menu");
  let anchorPos = null, focusPos = null, isDragging = false, toastTimer = null;

  function escXml(s) {{
    return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
  }}
  function showToast(msg) {{
    toast.textContent = msg;
    toast.style.display = "block";
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function() {{ toast.style.display = "none"; }}, 1200);
  }}
  function hideCtxMenu() {{
    if (ctxMenu) ctxMenu.style.display = "none";
  }}
  function openTvCtxMenu(tvRaw, x, y) {{
    const sym = String(tvRaw || "").trim().replace(/,+$/, "").trim();
    if (!sym || !ctxMenu) return;
    const chartUrl = "https://in.tradingview.com/chart/?symbol=" + encodeURIComponent(sym);
    ctxMenu.innerHTML =
      '<div class="ctx-hdr">' + escXml(sym) + '</div>' +
      '<a href="' + chartUrl + '" target="_blank" rel="noopener noreferrer" data-ctx-close="1">📈 Open Chart</a>' +
      '<button type="button" data-ctx-copy="' + escXml(sym) + '">📋 Copy Ticker</button>';
    ctxMenu.style.display = "block";
    const mw = ctxMenu.offsetWidth || 205;
    const mh = ctxMenu.offsetHeight || 115;
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    let left = x + 4;
    let top = y + 4;
    if (left + mw > vw - 6) left = Math.max(6, x - mw - 4);
    if (top + mh > vh - 6) top = Math.max(6, y - mh - 4);
    ctxMenu.style.left = Math.round(left) + "px";
    ctxMenu.style.top = Math.round(top) + "px";
  }}
  tbody.addEventListener("contextmenu", function(e) {{
    const td = e.target.closest("td.td-tv");
    if (!td) return;
    const tvSym = td.getAttribute("data-tv") || td.textContent;
    if (!tvSym || tvSym.trim() === "—" || tvSym.trim() === "N/A") return;
    e.preventDefault();
    e.stopPropagation();
    openTvCtxMenu(tvSym, e.clientX, e.clientY);
  }});
  if (ctxMenu) {{
    ctxMenu.addEventListener("click", function(e) {{
      const copyBtn = e.target.closest("[data-ctx-copy]");
      if (copyBtn) {{
        const txt = copyBtn.getAttribute("data-ctx-copy") || "";
        const ta = document.createElement("textarea");
        ta.value = txt;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.focus();
        ta.select();
        try {{ document.execCommand("copy"); showToast("Copied " + txt); }} catch (_) {{}}
        document.body.removeChild(ta);
        hideCtxMenu();
        return;
      }}
      if (e.target.closest("[data-ctx-close]")) {{
        setTimeout(hideCtxMenu, 30);
      }}
    }});
  }}
  document.addEventListener("mousedown", function(e) {{
    if (ctxMenu && !ctxMenu.contains(e.target)) hideCtxMenu();
  }});
  const wrapEl = document.querySelector(".wrap");
  if (wrapEl) wrapEl.addEventListener("scroll", hideCtxMenu, {{ passive: true }});

  function getCellPos(td) {{
    if (!td || !td.parentElement) return null;
    const rows = Array.from(tbody.querySelectorAll("tr"));
    const r = rows.indexOf(td.parentElement), c = td.cellIndex;
    return (r < 0 || c < 0) ? null : {{ r: r, c: c }};
  }}
  function clearSelection() {{
    tbody.querySelectorAll("td.cell-sel, td.cell-anchor").forEach(function(el) {{
      el.classList.remove("cell-sel", "cell-anchor");
    }});
    anchorPos = null; focusPos = null;
  }}
  function applySelection() {{
    tbody.querySelectorAll("td.cell-sel, td.cell-anchor").forEach(function(el) {{
      el.classList.remove("cell-sel", "cell-anchor");
    }});
    if (!anchorPos || !focusPos) return;
    const r1 = Math.min(anchorPos.r, focusPos.r), r2 = Math.max(anchorPos.r, focusPos.r);
    const c1 = Math.min(anchorPos.c, focusPos.c), c2 = Math.max(anchorPos.c, focusPos.c);
    const rows = tbody.querySelectorAll("tr");
    for (let r = r1; r <= r2; r++) {{
      const tr = rows[r]; if (!tr) continue;
      for (let c = c1; c <= c2; c++) {{
        const cell = tr.children[c]; if (!cell) continue;
        cell.classList.add("cell-sel");
        if (r === anchorPos.r && c === anchorPos.c) cell.classList.add("cell-anchor");
      }}
    }}
  }}
  function getSelectedText() {{
    if (!anchorPos || !focusPos) return {{ text: "", count: 0 }};
    const r1 = Math.min(anchorPos.r, focusPos.r), r2 = Math.max(anchorPos.r, focusPos.r);
    const c1 = Math.min(anchorPos.c, focusPos.c), c2 = Math.max(anchorPos.c, focusPos.c);
    const rows = tbody.querySelectorAll("tr");
    const lines = []; let count = 0;
    for (let r = r1; r <= r2; r++) {{
      const tr = rows[r]; if (!tr) continue;
      const vals = [];
      for (let c = c1; c <= c2; c++) {{
        const cell = tr.children[c]; if (!cell) continue;
        vals.push(cell.textContent.trim()); count++;
      }}
      lines.push(vals.join("\\t"));
    }}
    return {{ text: lines.join("\\n"), count: count }};
  }}
  function copySelectedToClipboard(ev) {{
    const res = getSelectedText();
    if (!res.count) return;
    if (ev && ev.clipboardData) {{
      ev.preventDefault(); ev.clipboardData.setData("text/plain", res.text);
      showToast("Copied " + res.count + (res.count === 1 ? " cell" : " cells"));
      return;
    }}
    const ta = document.createElement("textarea");
    ta.value = res.text; ta.style.position = "fixed"; ta.style.opacity = "0";
    ta.style.top = "0"; ta.style.left = "0";
    document.body.appendChild(ta); ta.focus(); ta.select();
    let ok = false;
    try {{ ok = document.execCommand("copy"); }} catch (_) {{ ok = false; }}
    document.body.removeChild(ta);
    if (!ok && navigator.clipboard && navigator.clipboard.writeText) {{
      navigator.clipboard.writeText(res.text).then(function() {{
        showToast("Copied " + res.count + (res.count === 1 ? " cell" : " cells"));
      }}).catch(function() {{}});
    }} else if (ok) {{
      showToast("Copied " + res.count + (res.count === 1 ? " cell" : " cells"));
    }}
  }}
  tbody.addEventListener("mousedown", function(e) {{
    if (e.button !== 0) return;
    const td = e.target.closest("td"); if (!td) return;
    const pos = getCellPos(td); if (!pos) return;
    e.preventDefault(); window.focus();
    if (e.shiftKey && anchorPos) focusPos = pos;
    else {{ anchorPos = pos; focusPos = pos; isDragging = true; }}
    applySelection();
  }});
  tbody.addEventListener("mouseenter", function(e) {{
    if (!isDragging || !anchorPos) return;
    const td = e.target.closest("td"); if (!td) return;
    const pos = getCellPos(td); if (!pos) return;
    focusPos = pos; applySelection();
  }}, true);
  document.addEventListener("mouseup", function() {{ isDragging = false; }});
  document.addEventListener("keydown", function(e) {{
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "c") {{
      if (anchorPos && focusPos) {{ e.preventDefault(); copySelectedToClipboard(null); }}
    }} else if (e.key === "Escape") {{ clearSelection(); hideCtxMenu(); }}
  }});
  document.addEventListener("copy", function(e) {{
    if (anchorPos && focusPos) copySelectedToClipboard(e);
  }});
  let sortCol = -1, sortAsc = false;
  tbl.querySelectorAll("thead th").forEach(function(th) {{
    th.addEventListener("click", function() {{
      clearSelection();
      const col = parseInt(th.getAttribute("data-col"), 10);
      const isNum = th.getAttribute("data-type") === "num";
      if (sortCol === col) sortAsc = !sortAsc;
      else {{ sortCol = col; sortAsc = !isNum; }}
      tbl.querySelectorAll("thead th").forEach(function(h) {{ h.classList.remove("sort-asc", "sort-desc"); }});
      th.classList.add(sortAsc ? "sort-asc" : "sort-desc");
      const rows = Array.from(tbody.querySelectorAll("tr"));
      rows.sort(function(a, b) {{
        const av = a.children[col].getAttribute("data-val") || "";
        const bv = b.children[col].getAttribute("data-val") || "";
        if (isNum) {{
          const an = av === "" ? -Infinity : parseFloat(av);
          const bn = bv === "" ? -Infinity : parseFloat(bv);
          return sortAsc ? (an - bn) : (bn - an);
        }}
        return sortAsc ? av.localeCompare(bv) : bv.localeCompare(av);
      }});
      rows.forEach(function(r, idx) {{
        r.children[0].textContent = String(idx + 1);
        r.children[0].setAttribute("data-val", String(idx + 1));
        tbody.appendChild(r);
      }});
    }});
  }});
}})();
</script>
</body>
</html>"""

    st.iframe(html_doc, width="stretch", height=iframe_h)

def render_filter_sidebar(active_segment="Options"):
    """Render the docked right Filters sidebar outside the table auto-refresh fragment."""
    if "saved_filters" not in st.session_state:
        st.session_state["saved_filters"] = dict(DEFAULT_FILTERS)

    sf = st.session_state["saved_filters"]
    is_spot = (active_segment == "Spot")

    with st.container(key="right_filter_sidebar"):
        dh_arrow, dh_title, dh_reset = st.columns([0.65, 1.85, 0.9], vertical_alignment="center")
        with dh_arrow:
            st.html(
                '<label for="of-filter-toggle-cb" id="of-filter-collapse-btn" class="of-sidebar-arrow-btn" '
                'title="Collapse Filters sidebar" aria-label="Collapse Filters sidebar">'
                '<span class="of-material-icon">keyboard_double_arrow_right</span></label>'
            )
        dh_title.markdown("### 🎛️ Filters")
        if dh_reset.button("↺", key="reset_filters_btn", help="Reset all filters", width="stretch"):
            st.session_state["saved_filters"] = dict(DEFAULT_FILTERS)
            for wk in (
                "search_query_input", "filter_metric_select", "min_pct_input_box",
                "max_pct_input_box", "min_strike_input_box", "max_lot_input_box",
                "chk_ltp_abv", "ltp_abv_val_input",
                "inside_filter_select", "diff_mode_select", "sort_by_select",
                "color_toggle_radio", "table_layout_radio", "chk_tv", "chk_tp", "chk_broker",
            ):
                st.session_state.pop(wk, None)
            st.rerun()

        st.markdown("---")
        metric_opts = ["%H", "%C", "%M", "%L", "%P"]
        zone_opts = ["All"] + [z for z, _ in ZONE_KPI_SPECS]
        diff_opts = ["H - C", "H - M", "H - L", "C - M", "C - L", "M - L"]
        sort_opts = (
            ["%P", "%H", "%C", "%M", "%L", "Diff", "Symbol", "Sr."]
            if is_spot
            else ["%P", "%H", "%C", "%M", "%L", "Diff", "Lot Size", "Symbol", "Sr."]
        )
        color_opts = ["On", "Off"]
        layout_opts = ["↔️ Split", "📈 CE Max", "📉 PE Max"]

        search_query = st.text_input(
            "🔍 Search",
            value=sf["search"],
            placeholder="Symbol or scrip...",
            help="Filter rows by symbol or scrip text (case-insensitive).",
            key="search_query_input",
        )
        if not is_spot:
            layout_view = st.radio(
                "Layout",
                options=layout_opts,
                index=layout_opts.index(sf["layout"]) if sf["layout"] in layout_opts else 0,
                horizontal=False,
                help="Split shows Calls and Puts side-by-side; CE Max or PE Max expands one side to full width.",
                key="table_layout_radio",
            )
        else:
            layout_view = sf["layout"]

        z_col, d_col = st.columns(2)
        inside_filter = z_col.selectbox(
            "🎯 Zone",
            options=zone_opts,
            index=zone_opts.index(sf["inside"]) if sf["inside"] in zone_opts else 0,
            help="Filter by where LTP sits relative to Reference H (High), C (Close), M ((H+L)/2), and L (Low).",
            key="inside_filter_select",
        )
        diff_mode = d_col.selectbox(
            "📐 Diff",
            options=diff_opts,
            index=diff_opts.index(sf.get("diff_mode", "C - L")) if sf.get("diff_mode", "C - L") in diff_opts else 0,
            help="Calculate the Diff column between reference levels (H, C, M, L), e.g., C - L.",
            key="diff_mode_select",
        )

        if st.session_state.get("sort_by_select") not in sort_opts:
            st.session_state.pop("sort_by_select", None)
        saved_sort = sf["sort_by"] if sf["sort_by"] in sort_opts else "%P"

        fm_col, s_col = st.columns(2)
        filter_metric = fm_col.selectbox(
            "Filter Metric",
            options=metric_opts,
            index=metric_opts.index(sf["filter_metric"]) if sf["filter_metric"] in metric_opts else 1,
            help="%H/%C/%M/%L = (LTP / level) × 100 · %P = ((LTP - PrevClose) / PrevClose) × 100 vs previous day close.",
            key="filter_metric_select",
        )
        sort_by = s_col.selectbox(
            "↕️ Sort By",
            options=sort_opts,
            index=sort_opts.index(saved_sort),
            help="Column used to sort table rows (%P, %H, %C, %M, %L, Diff, Symbol, or Sr.).",
            key="sort_by_select",
        )

        p1, p2 = st.columns(2)
        min_pct_input = p1.text_input(
            "🔺 Min %",
            value=sf["min_pct"],
            placeholder=">= 90",
            help="Keep rows where the selected Filter Metric is >= this value.",
            key="min_pct_input_box",
        )
        max_pct_input = p2.text_input(
            "🔻 Max %",
            value=sf["max_pct"],
            placeholder="<= 140",
            help="Keep rows where the selected Filter Metric is <= this value.",
            key="max_pct_input_box",
        )

        if not is_spot:
            m1, m2 = st.columns(2)
            min_strike_input = m1.text_input(
                "Min Strike",
                value=sf["min_strike"],
                placeholder=">= Strike",
                help="Keep option contracts with StrikePrice >= this value.",
                key="min_strike_input_box",
            )
            max_lot_input = m2.text_input(
                "📦 Max Lot",
                value=sf["max_lot"],
                placeholder="<= Lot",
                help="Keep option contracts with Lot Size <= this value.",
                key="max_lot_input_box",
            )
            chk_ltp_abv = sf.get("chk_ltp_abv", True)
            ltp_abv_val = float(sf.get("ltp_abv_val", 1500.0))
        else:
            min_strike_input = sf["min_strike"]
            max_lot_input = sf["max_lot"]
            ltp_c1, ltp_c2 = st.columns([0.95, 1.35], vertical_alignment="center", gap="small")
            chk_ltp_abv = ltp_c1.checkbox(
                "LTP Abv",
                value=sf.get("chk_ltp_abv", True),
                help="Keep Spot stocks with LTP strictly above the specified price.",
                key="chk_ltp_abv",
            )
            ltp_abv_val = ltp_c2.number_input(
                "LTP Abv Value",
                min_value=0.0,
                value=float(sf.get("ltp_abv_val", 1500.0)),
                step=50.0,
                format="%.2f",
                key="ltp_abv_val_input",
                label_visibility="collapsed",
            )

        color_toggle = st.radio(
            "🎨 Shading",
            options=color_opts,
            index=color_opts.index(sf["color"]) if sf["color"] in color_opts else 0,
            horizontal=True,
            help="Toggle heatmap shading on %P, %H/%C/%M/%L, and gray highlight on M when LTP < M.",
            key="color_toggle_radio",
        )

        st.caption("Scrip Columns", help="TV: Tradingview Scrip · TP: Trade Point Scrip · Broker: Broker Scrip")
        sc1, sc2, sc3 = st.columns([0.85, 0.85, 1.3], gap="small")
        show_tv_scrip = sc1.checkbox("TV", value=sf["chk_tv"], key="chk_tv")
        show_tp_scrip = sc2.checkbox("TP", value=sf["chk_tp"], key="chk_tp")
        show_broker_scrip = sc3.checkbox("Broker", value=sf["chk_broker"], key="chk_broker")

        st.session_state["saved_filters"] = {
            "search": search_query,
            "filter_metric": filter_metric,
            "min_pct": min_pct_input,
            "max_pct": max_pct_input,
            "min_strike": min_strike_input,
            "max_lot": max_lot_input,
            "chk_ltp_abv": chk_ltp_abv,
            "ltp_abv_val": ltp_abv_val,
            "inside": inside_filter,
            "diff_mode": diff_mode,
            "sort_by": sort_by,
            "color": color_toggle,
            "layout": layout_view,
            "chk_tv": show_tv_scrip,
            "chk_tp": show_tp_scrip,
            "chk_broker": show_broker_scrip,
        }

    # Client-side CSS checkbox toggle so opening/closing Filters never triggers a table reload
    st.html(
        '<input type="checkbox" id="of-filter-toggle-cb" '
        'style="position:fixed;opacity:0;pointer-events:none;width:0;height:0;" />'
        '<label for="of-filter-toggle-cb" id="of-filter-expand-btn" '
        'class="of-sidebar-arrow-btn of-filter-expand-btn" '
        'title="Open Filters sidebar" aria-label="Open Filters sidebar">'
        '<span class="of-material-icon">keyboard_double_arrow_left</span></label>'
    )
    return st.session_state["saved_filters"]

def _resolve_ltp_series(df, access_token, api_provider, client_id, ws_creds, fetch_live, snapshot_key):
    """Fetch or resolve cached live LTP for instrument_key rows with Bhavcopy fallback."""
    if access_token:
        all_keys = df['instrument_key'].dropna().unique().tolist()
        key_map = None
        if 'definedge_key' in df.columns:
            key_map = dict(zip(df['instrument_key'], df['definedge_key']))

        cached_snapshot = st.session_state.get(snapshot_key)
        has_all_keys = isinstance(cached_snapshot, dict) and all(k in cached_snapshot for k in all_keys)

        if fetch_live or not has_all_keys:
            fetched_data = fetch_ltp(
                all_keys,
                access_token,
                provider=api_provider,
                client_id=client_id,
                ws_creds=ws_creds,
                key_map=key_map,
            )
            if fetched_data:
                merged_disk = load_ltp_cache()
                merged_disk.update(fetched_data)
                save_ltp_cache(merged_disk)
                st.session_state[snapshot_key] = fetched_data
                ltp_cache = fetched_data
            else:
                ltp_cache = cached_snapshot if isinstance(cached_snapshot, dict) else load_ltp_cache()
                st.session_state[snapshot_key] = ltp_cache
                st.warning(f"⚠️ Failed to fetch live LTP from {api_provider}. Make sure your credentials are valid. Displaying last cached data.")
        else:
            ltp_cache = cached_snapshot

        ltp_data = {k: ltp_cache.get(k, 0.0) for k in all_keys}
        df['ltp'] = df['instrument_key'].map(ltp_data).fillna(0.0)
    else:
        df['ltp'] = 0.0
        st.warning(f"Enter Credentials for {api_provider} in sidebar to see live LTP.")

    def clean_ltp(row):
        ltp = row.get('ltp', 0.0)
        if ltp > 0:
            return ltp
        last_price = row.get('LastPrice', 0.0)
        cls_price = row.get('ClsPric', 0.0)
        return last_price if last_price > 0 else cls_price

    df['ltp'] = df.apply(clean_ltp, axis=1)
    return df

def _enrich_hcl_metrics(df, diff_mode="C - L", center_zero=False):
    """Compute H, C, M, L, %H, %C, %M, %L, %P, and Diff columns on a working dataframe."""
    if 'HighPrice' in df.columns and (df['HighPrice'] > 0).any():
        df['H'] = df['HighPrice']
    else:
        df['H'] = 0.0
        high_cache = load_ref_high_cache()
        if high_cache:
            df['H'] = df['instrument_key'].map(high_cache).fillna(df['H'])

    df['C'] = df['ClsPric'] if 'ClsPric' in df.columns else 0.0
    df['L'] = df['LowPrice'] if 'LowPrice' in df.columns else 0.0
    h_num = pd.to_numeric(df['H'], errors='coerce').fillna(0.0)
    l_num = pd.to_numeric(df['L'], errors='coerce').fillna(0.0)
    df['M'] = (h_num + l_num) / 2.0

    def _ratio_pct(num_col, denom_col):
        denom = pd.to_numeric(df[denom_col], errors='coerce').fillna(0.0)
        num = pd.to_numeric(df[num_col], errors='coerce').fillna(0.0)
        valid = (denom > 0) & (num > 0)
        out = pd.Series(0.0, index=df.index)
        if center_zero:
            out[valid] = (((num[valid] - denom[valid]) / denom[valid]) * 100.0).round(2)
        else:
            out[valid] = ((num[valid] / denom[valid]) * 100.0).round(2)
        return out

    df['%H'] = _ratio_pct('ltp', 'H')
    df['%C'] = _ratio_pct('ltp', 'C')
    df['%M'] = _ratio_pct('ltp', 'M')
    df['%L'] = _ratio_pct('ltp', 'L')

    prev = pd.to_numeric(df.get('PrevClose', 0.0), errors='coerce').fillna(0.0)
    ltp_num = pd.to_numeric(df['ltp'], errors='coerce').fillna(0.0)
    valid_p = (prev > 0) & (ltp_num > 0)
    pct_p = pd.Series(0.0, index=df.index)
    pct_p[valid_p] = (((ltp_num[valid_p] - prev[valid_p]) / prev[valid_p]) * 100.0).round(2)
    df['%P'] = pct_p

    if diff_mode == "H - L":
        df['Diff'] = df['H'] - df['L']
    elif diff_mode == "H - C":
        df['Diff'] = df['H'] - df['C']
    elif diff_mode == "M - L":
        df['Diff'] = df['M'] - df['L']
    elif diff_mode == "H - M":
        df['Diff'] = df['H'] - df['M']
    elif diff_mode == "C - M":
        df['Diff'] = df['C'] - df['M']
    else:
        df['Diff'] = df['C'] - df['L']
    return df

def _apply_common_filters(df, sf, active_segment="Options"):
    """Apply search, % range, Strike/Lot (Options only), and Zone filters, returning (filtered_df, active_chips)."""
    search_query = sf["search"]
    filter_metric = sf["filter_metric"]
    min_pct_input = sf["min_pct"]
    max_pct_input = sf["max_pct"]
    min_strike_input = sf["min_strike"]
    max_lot_input = sf["max_lot"]
    inside_filter = sf["inside"]
    diff_mode = sf.get("diff_mode", "C - L")
    sort_by = sf["sort_by"]

    active_chips = []
    if search_query.strip():
        active_chips.append(f"🔍 {search_query.strip()}")
    if active_segment == "Options":
        if min_strike_input.strip():
            active_chips.append(f"Strike ≥ {min_strike_input.strip()}")
        if max_lot_input.strip():
            active_chips.append(f"Lot ≤ {max_lot_input.strip()}")
    else:
        if sf.get("chk_ltp_abv", True):
            active_chips.append(f"LTP > {float(sf.get('ltp_abv_val', 1500.0)):g}")
    if min_pct_input.strip() or max_pct_input.strip():
        active_chips.append(f"{filter_metric}: {min_pct_input.strip() or '—'} to {max_pct_input.strip() or '—'}")
    if inside_filter != "All":
        active_chips.append(f"🎯 {inside_filter}")
    active_chips.append(f"📐 Diff: {diff_mode}")
    active_chips.append(f"↕️ {sort_by}")

    if search_query.strip():
        q = search_query.strip().lower()
        search_mask = df.astype(str).apply(
            lambda col: col.str.lower().str.contains(q, regex=False)
        ).any(axis=1)
        df = df[search_mask]

    if min_pct_input.strip():
        try:
            df = df[df[filter_metric] >= float(min_pct_input.strip())]
        except ValueError:
            pass

    if max_pct_input.strip():
        try:
            df = df[df[filter_metric] <= float(max_pct_input.strip())]
        except ValueError:
            pass

    if active_segment == "Options":
        if min_strike_input.strip() and 'StrikePrice' in df.columns:
            try:
                df = df[df['StrikePrice'] >= float(min_strike_input.strip())]
            except ValueError:
                pass
        if max_lot_input.strip() and 'Lot Size' in df.columns:
            try:
                df = df[df['Lot Size'] <= float(max_lot_input.strip())]
            except ValueError:
                pass
    elif sf.get("chk_ltp_abv", True):
        ltp_abv_val = float(sf.get("ltp_abv_val", 1500.0))
        df = df[df['ltp'] > ltp_abv_val]

    if inside_filter != "All":
        df = df[_get_zone_mask(df, inside_filter)]

    return df, active_chips

def _sort_and_index_df(df_in, sort_by):
    """Sort table rows according to the active Sort By selection and assign 1..N 'Sr.' index."""
    df_out = df_in.copy()
    sort_column = sort_by
    sort_ascending = False
    if sort_by == 'Sr.':
        sort_column = 'Symbol'
        sort_ascending = True
    elif sort_by in ('Symbol', 'Diff'):
        sort_ascending = True

    if sort_column not in df_out.columns:
        sort_column = '%P'
        sort_ascending = False

    if sort_column in df_out.columns:
        df_out = df_out.sort_values(by=sort_column, ascending=sort_ascending)

    df_out.index = range(1, len(df_out) + 1)
    df_out.index.name = 'Sr.'
    return df_out

def _build_hcl_styling(sf, center_zero=False):
    """Return dynamic table styling functions and number format dict matching current Filters."""
    color_toggle = sf["color"]
    filter_metric = sf["filter_metric"]
    is_filter_active = bool(sf["min_pct"].strip() or sf["max_pct"].strip())

    def color_p_percent(s):
        if color_toggle == "Off":
            return [''] * len(s)
        styles = []
        s_numeric = pd.to_numeric(s, errors='coerce').fillna(0)
        is_filtered_col = is_filter_active and (s.name == filter_metric)
        max_pos = s_numeric[s_numeric > 0].max() if not s_numeric[s_numeric > 0].empty else 1
        min_neg = s_numeric[s_numeric < 0].min() if not s_numeric[s_numeric < 0].empty else -1
        for val in s_numeric:
            if is_filtered_col:
                styles.append(f"background-color: {THEME['filtered_bg']}; color: {THEME['filtered_text']};")
                continue
            if val == 0:
                styles.append('')
            elif val > 0:
                intensity = val / max_pos
                alpha = 0.16 + (0.74 * intensity)
                text_color = '#ffffff' if (alpha > 0.52 or THEME_MODE == 'dark') else THEME['cell_text']
                styles.append(f'background-color: rgba(16, 185, 129, {alpha}); color: {text_color};')
            else:
                intensity = val / min_neg
                alpha = 0.16 + (0.74 * intensity)
                text_color = '#ffffff' if (alpha > 0.52 or THEME_MODE == 'dark') else THEME['cell_text']
                styles.append(f'background-color: rgba(239, 68, 68, {alpha}); color: {text_color};')
        return styles

    def color_hcl_percent(s):
        if center_zero:
            return color_p_percent(s)
        if color_toggle == "Off":
            return [''] * len(s)
        styles = []
        s_numeric = pd.to_numeric(s, errors='coerce').fillna(0)
        is_filtered_col = is_filter_active and (s.name == filter_metric)
        max_pos = s_numeric[s_numeric > 85].max() if not s_numeric[s_numeric > 85].empty else 86
        range_pos = max_pos - 85 if max_pos > 85 else 1
        for val in s_numeric:
            if is_filtered_col:
                styles.append(f"background-color: {THEME['filtered_bg']}; color: {THEME['filtered_text']};")
                continue
            if val <= 85:
                styles.append('')
            else:
                intensity = min((val - 85) / range_pos, 1.0)
                alpha = 0.16 + (0.74 * intensity)
                text_color = '#ffffff' if (alpha > 0.52 or THEME_MODE == 'dark') else THEME['cell_text']
                styles.append(f'background-color: rgba(16, 185, 129, {alpha}); color: {text_color};')
        return styles

    def color_m_below_ltp(df_view):
        styles = pd.DataFrame('', index=df_view.index, columns=df_view.columns)
        if color_toggle == "Off" or 'M' not in df_view.columns or 'ltp' not in df_view.columns:
            return styles
        ltp_num = pd.to_numeric(df_view['ltp'], errors='coerce').fillna(0.0)
        m_num = pd.to_numeric(df_view['M'], errors='coerce').fillna(0.0)
        below_mask = (m_num > 0) & (ltp_num < m_num)
        gray_bg = '#4b5563' if THEME_MODE == 'dark' else '#d1d5db'
        styles.loc[below_mask, 'M'] = f"background-color: {gray_bg}; color: {THEME['cell_text']};"
        return styles

    format_dict = {
        '%H': '{:.2f}%',
        '%C': '{:.2f}%',
        '%M': '{:.2f}%',
        '%L': '{:.2f}%',
        '%P': '{:.2f}%',
        'H': '{:.2f}',
        'C': '{:.2f}',
        'M': '{:.2f}',
        'L': '{:.2f}',
        'Diff': '{:.2f}',
        'ltp': '{:.2f}',
        'StrikePrice': '{:.2f}',
        'Lot Size': '{:d}',
    }
    return color_hcl_percent, color_p_percent, color_m_below_ltp, format_dict

def _append_scrip_cols(display_cols, df_ref, sf):
    """Append visible scrip columns in consistent TV / TP / Broker order."""
    if sf["chk_tv"] and 'Tradingview Scrip' in df_ref.columns:
        display_cols.append('Tradingview Scrip')
    if sf["chk_tp"] and 'Trade Point Scrip' in df_ref.columns:
        display_cols.append('Trade Point Scrip')
    if sf["chk_broker"] and 'Broker Scrip' in df_ref.columns:
        display_cols.append('Broker Scrip')
    return [col for col in display_cols if col in df_ref.columns]

def _render_kpi_strip(df, count_label, count_sub, include_option_type=True, advance_zone=False):
    """Render the shared 5-card KPI summary strip with rotating Zone card on each refresh."""
    total_cnt = len(df)
    abv_m_cnt = int((df['ltp'] > df['M']).sum()) if total_cnt else 0
    blw_m_cnt = int((df['ltp'] < df['M']).sum()) if total_cnt else 0

    if advance_zone:
        zone_idx = (st.session_state.get("zone_kpi_idx", -1) + 1) % len(ZONE_KPI_SPECS)
        st.session_state["zone_kpi_idx"] = zone_idx
    else:
        zone_idx = st.session_state.get("zone_kpi_idx", 0) % len(ZONE_KPI_SPECS)
    zone_name, zone_desc = ZONE_KPI_SPECS[zone_idx]
    zone_cnt = int(_get_zone_mask(df, zone_name).sum()) if total_cnt else 0
    zone_pct = round((zone_cnt / total_cnt) * 100, 1) if total_cnt else 0.0

    pos_p_cnt = int((df['%P'] > 0).sum()) if total_cnt else 0
    breadth_pct = round((pos_p_cnt / total_cnt) * 100, 1) if total_cnt else 0.0
    abv_m_pct = round((abv_m_cnt / total_cnt) * 100, 1) if total_cnt else 0.0
    blw_m_pct = round((blw_m_cnt / total_cnt) * 100, 1) if total_cnt else 0.0
    if total_cnt:
        top_row = df.loc[df['%P'].idxmax()]
        top_mover = f"{top_row['Symbol']} {top_row['OptionType']}" if include_option_type else f"{top_row['Symbol']}"
        top_mover_pct = f"{top_row['%P']:+.2f}%"
    else:
        top_mover = "—"
        top_mover_pct = "No matching rows"

    st.markdown(f"""
<div class="of-kpi-grid">
    <div class="of-kpi-card">
        <div class="of-kpi-label">{count_label}</div>
        <div class="of-kpi-value">{total_cnt}</div>
        <div class="of-kpi-sub">{count_sub}</div>
    </div>
    <div class="of-kpi-card">
        <div class="of-kpi-label">Above M / Below M</div>
        <div class="of-kpi-value" style="color: {THEME['kpi_blue']};">{abv_m_cnt} / {blw_m_cnt}</div>
        <div class="of-kpi-sub">{abv_m_pct}% above · {blw_m_pct}% below</div>
    </div>
    <div class="of-kpi-card">
        <div class="of-kpi-label">Zone: {zone_name}</div>
        <div class="of-kpi-value" style="color: {THEME['kpi_blue']};">{zone_cnt}</div>
        <div class="of-kpi-sub">{zone_pct}% · {zone_desc}</div>
    </div>
    <div class="of-kpi-card">
        <div class="of-kpi-label">Bullish Breadth (%P &gt; 0)</div>
        <div class="of-kpi-value">{breadth_pct}%</div>
        <div class="of-kpi-sub">{pos_p_cnt} of {total_cnt} positive</div>
    </div>
    <div class="of-kpi-card">
        <div class="of-kpi-label">Top Mover (%P)</div>
        <div class="of-kpi-value" style="font-size: 1.12rem;">{top_mover}</div>
        <div class="of-kpi-sub" style="color: {THEME['kpi_green']}; font-weight: 700;">{top_mover_pct}</div>
    </div>
</div>
""", unsafe_allow_html=True)

def display_option_chain(df, access_token, api_provider="Definedge", client_id="", ws_creds=None, filters=None, fetch_live=True):
    if df.empty:
        st.info("No data to display. Fetch or upload NSE Bhavcopy files in the sidebar.")
        return

    df = df.copy()
    df = _resolve_ltp_series(df, access_token, api_provider, client_id, ws_creds, fetch_live, 'ltp_snapshot_options')

    # Ensure Lot Size from NSE_FO is numeric int
    if 'Lot Size' not in df.columns:
        df['Lot Size'] = 0
    else:
        df['Lot Size'] = pd.to_numeric(df['Lot Size'], errors='coerce').fillna(0).astype(int)

    sf = filters if filters is not None else st.session_state.get("saved_filters", dict(DEFAULT_FILTERS))
    df = _enrich_hcl_metrics(df, diff_mode=sf.get("diff_mode", "C - L"), center_zero=False)

    main_col = st.container()
    df, active_chips = _apply_common_filters(df, sf, active_segment="Options")

    with main_col:
        chips_html = "".join(f'<span class="of-chip">{c}</span>' for c in active_chips)
        st.markdown(f'<div class="of-active-bar">{chips_html}</div>', unsafe_allow_html=True)

    sort_by = sf["sort_by"]
    calls_df = _sort_and_index_df(df[df['OptionType'] == 'CE'], sort_by)
    puts_df = _sort_and_index_df(df[df['OptionType'] == 'PE'], sort_by)

    display_cols = [
        'Symbol', 'StrikePrice', 'Lot Size', 'ltp', '%P', 'H', '%H', 'C', '%C',
        'M', '%M', 'L', '%L', 'Diff'
    ]
    display_cols = _append_scrip_cols(display_cols, calls_df, sf)

    with main_col:
        _render_kpi_strip(df, "Filtered Contracts", f"{len(calls_df)} CE · {len(puts_df)} PE", include_option_type=True, advance_zone=fetch_live)

        color_hcl_percent, color_p_percent, color_m_below_ltp, format_dict = _build_hcl_styling(sf)
        layout_view = sf["layout"]

        if layout_view == "↔️ Split":
            col1, col2 = st.columns(2)
            with col1:
                _render_side_section(
                    "📈 Calls (CE)", "CE", "of-count-ce",
                    calls_df, display_cols, color_hcl_percent, color_p_percent, color_m_below_ltp, format_dict, THEME,
                )

            with col2:
                _render_side_section(
                    "📉 Puts (PE)", "PE", "of-count-pe",
                    puts_df, display_cols, color_hcl_percent, color_p_percent, color_m_below_ltp, format_dict, THEME,
                )

        elif layout_view == "📈 CE Max":
            _render_side_section(
                "📈 Calls (CE)", "CE", "of-count-ce",
                calls_df, display_cols, color_hcl_percent, color_p_percent, color_m_below_ltp, format_dict, THEME,
            )

        elif layout_view == "📉 PE Max":
            _render_side_section(
                "📉 Puts (PE)", "PE", "of-count-pe",
                puts_df, display_cols, color_hcl_percent, color_p_percent, color_m_below_ltp, format_dict, THEME,
            )

def display_spot_chain(df, access_token, api_provider="Definedge", client_id="", ws_creds=None, filters=None, fetch_live=True):
    """Render the F&O Stocks Spot segment dashboard with shared metrics, filters, and CSV export."""
    if df.empty:
        st.info("No Spot data to display. Fetch or upload '4. Equity (CM) Bhavcopy' in the sidebar.")
        return

    df = df.copy()
    df = _resolve_ltp_series(df, access_token, api_provider, client_id, ws_creds, fetch_live, 'ltp_snapshot_spot')

    sf = filters if filters is not None else st.session_state.get("saved_filters", dict(DEFAULT_FILTERS))
    df = _enrich_hcl_metrics(df, diff_mode=sf.get("diff_mode", "C - L"), center_zero=True)

    main_col = st.container()
    df, active_chips = _apply_common_filters(df, sf, active_segment="Spot")

    with main_col:
        chips_html = "".join(f'<span class="of-chip">{c}</span>' for c in active_chips)
        st.markdown(f'<div class="of-active-bar">{chips_html}</div>', unsafe_allow_html=True)

    spot_df = _sort_and_index_df(df, sf["sort_by"])
    display_cols = ['Symbol', 'ltp', '%P', 'H', '%H', 'C', '%C', 'M', '%M', 'L', '%L', 'Diff']
    display_cols = _append_scrip_cols(display_cols, spot_df, sf)

    with main_col:
        _render_kpi_strip(spot_df, "Filtered Stocks", "F&amp;O Spot Universe", include_option_type=False, advance_zone=fetch_live)

        color_hcl_percent, color_p_percent, color_m_below_ltp, spot_format_dict = _build_hcl_styling(sf, center_zero=True)
        _render_side_section(
            "📈 Spot (F&amp;O Stocks)", "SPOT", "of-count-spot",
            spot_df, display_cols, color_hcl_percent, color_p_percent, color_m_below_ltp, spot_format_dict, THEME,
        )

# Secret Handling (Client View Mode vs Sidebar Admin Mode)
def has_secret(key):
    """Return True if key exists in st.secrets without failing when no secrets.toml exists."""
    try:
        return key in st.secrets
    except st.errors.StreamlitSecretNotFoundError:
        return False

is_client_view = (
    has_secret("UPSTOX_ACCESS_TOKEN")
    or has_secret("ALICEBLUE_USER_SESSION")
    or ((has_secret("ALICEBLUE_APP_KEY") or has_secret("ALICEBLUE_APP_CODE")) and has_secret("ALICEBLUE_API_SECRET"))
    or (has_secret("DEFINEDGE_API_TOKEN") and has_secret("DEFINEDGE_API_SECRET"))
)

if is_client_view:
    if has_secret("DEFINEDGE_API_TOKEN") and has_secret("DEFINEDGE_API_SECRET"):
        api_provider = "Definedge"
        api_token = str(st.secrets["DEFINEDGE_API_TOKEN"]).strip()
        api_secret = str(st.secrets["DEFINEDGE_API_SECRET"]).strip()
        
        access_token = st.session_state.get('definedge_session_key', "")
        ws_creds = st.session_state.get('definedge_ws_creds', {})
        client_id = ""
        
        st.markdown("""
        <style>
            [data-testid="stSidebar"] {display: none;}
            .block-container {
                padding-top: 3.5rem !important;
            }
        </style>
        """, unsafe_allow_html=True)
        
        # If we don't have a valid session key, we must interrupt the app to ask for OTP
        if not access_token:
            render_header()
            st.info("🔒 Definedge Authentication Required")
            
            if 'definedge_otp_token' not in st.session_state:
                if st.button("Request Login OTP"):
                    with st.spinner("Requesting OTP to your mobile/email..."):
                        otp_token, msg = login_definedge_step1(api_token, api_secret)
                        if otp_token:
                            st.session_state['definedge_otp_token'] = otp_token
                            st.rerun()
                        else:
                            st.error(msg)
            else:
                manual_otp = st.text_input("Enter the 6-Digit OTP you received", max_chars=6)
                col1, col2 = st.columns([1, 4])
                if col1.button("Verify & Login"):
                    with st.spinner("Logging in..."):
                        session_data, msg = login_definedge_step2(api_token, api_secret, st.session_state['definedge_otp_token'], manual_otp)
                        if session_data:
                            st.session_state['definedge_session_key'] = session_data["api_session_key"]
                            st.session_state['definedge_ws_creds'] = session_data
                            st.success("Success! Loading Dashboard...")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error(msg)
                if col2.button("Cancel / Resend"):
                    del st.session_state['definedge_otp_token']
                    st.rerun()
            st.stop() # Prevents the rest of the app from rendering until logged in

    elif has_secret("ALICEBLUE_USER_SESSION"):
        api_provider = "AliceBlue"
        access_token = str(st.secrets["ALICEBLUE_USER_SESSION"]).strip()
        ws_creds = {}
        client_id = ""

        st.markdown("""
        <style>
            [data-testid="stSidebar"] {display: none;}
            .block-container {
                padding-top: 3.5rem !important;
            }
        </style>
        """, unsafe_allow_html=True)

    elif (has_secret("ALICEBLUE_APP_KEY") or has_secret("ALICEBLUE_APP_CODE")) and has_secret("ALICEBLUE_API_SECRET"):
        api_provider = "AliceBlue"
        ab_app = str(st.secrets.get("ALICEBLUE_APP_KEY") or st.secrets.get("ALICEBLUE_APP_CODE") or "").strip()
        ab_sec = str(st.secrets["ALICEBLUE_API_SECRET"]).strip()
        access_token = st.session_state.get("aliceblue_user_session", "")
        ws_creds = {}
        client_id = ""

        st.markdown("""
        <style>
            [data-testid="stSidebar"] {display: none;}
            .block-container {
                padding-top: 3.5rem !important;
            }
        </style>
        """, unsafe_allow_html=True)

        qp_low = {k.lower(): v for k, v in st.query_params.items()}
        if not access_token and qp_low.get("authcode") and qp_low.get("userid"):
            sess, msg = login_aliceblue_get_session(qp_low["userid"], qp_low["authcode"], ab_sec)
            st.query_params.clear()
            if sess:
                st.session_state["aliceblue_user_session"] = sess["user_session"]
                st.rerun()
            else:
                st.error(msg)

        if not access_token:
            render_header()
            st.info("🔒 AliceBlue Authentication Required")
            st.link_button("🔗 Login with AliceBlue", get_aliceblue_login_url(ab_app))
            pasted = st.text_input("Or paste Redirect URL (if not redirected back here)", type="password").strip()
            if pasted and st.button("Verify & Login"):
                ac, uid = _parse_aliceblue_callback(pasted)
                sess, msg = login_aliceblue_get_session(uid, ac, ab_sec)
                if sess:
                    st.session_state["aliceblue_user_session"] = sess["user_session"]
                    st.rerun()
                else:
                    st.error(msg)
            st.stop()
            
    else:
        api_provider = "Upstox"
        access_token = st.secrets.get("UPSTOX_ACCESS_TOKEN", "")
        ws_creds = {}
        client_id = ""
        
        st.markdown("""
        <style>
            [data-testid="stSidebar"] {display: none;}
            .block-container {
                padding-top: 3.5rem !important;
            }
        </style>
        """, unsafe_allow_html=True)

    auto_refresh = True
    refresh_interval = 15
    target_expiry_idx = 0

else:
    with st.sidebar:
        st.title("⚙️ Control Panel")
        
        creds = load_api_creds()
        if creds.get("aliceblue_session") and not (creds.get("definedge_session_key") or creds.get("upstox_token")):
            default_provider_idx = 2
        elif creds.get("upstox_token") and not creds.get("definedge_session_key"):
            default_provider_idx = 1
        else:
            default_provider_idx = 0

        api_provider = st.radio(
            "API Provider",
            ["Definedge", "Upstox", "AliceBlue"],
            index=default_provider_idx,
            horizontal=True,
        )
        
        if api_provider == "Upstox":
            saved_token = creds.get('upstox_token', '')
            access_token = st.text_input("Upstox Access Token", value=saved_token, type="password")
            ws_creds = {}
            client_id = ""
            if access_token != saved_token:
                creds['upstox_token'] = access_token
                save_api_creds(creds)
        elif api_provider == "AliceBlue":
            ws_creds = {}
            client_id = ""
            saved_ab_app = creds.get("aliceblue_app_code", "")
            saved_ab_sec = creds.get("aliceblue_api_secret", "")
            saved_ab_sess = creds.get("aliceblue_session", "")

            ab_app = st.text_input("AliceBlue App Key", value=saved_ab_app, type="password").strip()
            ab_sec = st.text_input("AliceBlue API Secret", value=saved_ab_sec, type="password").strip()

            if ab_app != saved_ab_app or ab_sec != saved_ab_sec:
                creds["aliceblue_app_code"] = ab_app
                creds["aliceblue_api_secret"] = ab_sec
                creds["aliceblue_session"] = ""
                save_api_creds(creds)
                saved_ab_sess = ""

            access_token = saved_ab_sess

            qp_low = {k.lower(): v for k, v in st.query_params.items()}
            if not access_token and ab_app and ab_sec and qp_low.get("authcode") and qp_low.get("userid"):
                with st.spinner("Completing AliceBlue login..."):
                    session_data, msg = login_aliceblue_get_session(qp_low["userid"], qp_low["authcode"], ab_sec)
                st.query_params.clear()
                if session_data:
                    creds["aliceblue_session"] = session_data["user_session"]
                    creds["aliceblue_user_id"] = session_data.get("client_id", qp_low["userid"])
                    save_api_creds(creds)
                    st.success("Connected to AliceBlue!")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error(msg)

            if ab_app and ab_sec and not access_token:
                st.link_button(
                    "🔗 Login with AliceBlue",
                    get_aliceblue_login_url(ab_app),
                    use_container_width=True,
                )
                pasted = st.text_input(
                    "Redirect URL (only if not auto-redirected)",
                    value="",
                    type="password",
                    placeholder="http://localhost:8503/?authCode=...&userId=...",
                ).strip()
                if pasted and st.button("Verify & Login", use_container_width=True):
                    ac, uid = _parse_aliceblue_callback(pasted)
                    if not (ac and uid):
                        st.error("Paste the full redirect URL containing both authCode and userId.")
                    else:
                        with st.spinner("Verifying AliceBlue session..."):
                            session_data, msg = login_aliceblue_get_session(uid, ac, ab_sec)
                        if session_data:
                            creds["aliceblue_session"] = session_data["user_session"]
                            creds["aliceblue_user_id"] = session_data.get("client_id", uid)
                            save_api_creds(creds)
                            st.success("Connected to AliceBlue!")
                            time.sleep(0.5)
                            st.rerun()
                        else:
                            st.error(msg)
            elif access_token:
                st.success("Connected to AliceBlue ✅")
                if st.button("Logout of AliceBlue", use_container_width=True):
                    creds["aliceblue_session"] = ""
                    save_api_creds(creds)
                    st.rerun()
        else:
            saved_definedge_token = creds.get('definedge_token', '')
            saved_definedge_secret = creds.get('definedge_secret', '')
            
            api_token = st.text_input("Definedge API Token", value=saved_definedge_token, type="password").strip()
            api_secret = st.text_input("Definedge API Secret", value=saved_definedge_secret, type="password").strip()
            
            # If the base credentials change, completely log the user out
            if api_token != saved_definedge_token or api_secret != saved_definedge_secret:
                creds['definedge_token'] = api_token
                creds['definedge_secret'] = api_secret
                creds['definedge_session_key'] = ''
                creds['definedge_uid'] = ''
                creds['definedge_actid'] = ''
                creds['definedge_susertoken'] = ''
                save_api_creds(creds)
                if 'definedge_otp_token' in st.session_state:
                    del st.session_state['definedge_otp_token']
            
            client_id = ""
            access_token = creds.get('definedge_session_key', '')
            ws_creds = {
                'uid': creds.get('definedge_uid', ''),
                'actid': creds.get('definedge_actid', ''),
                'susertoken': creds.get('definedge_susertoken', ''),
            }
            
            if api_token and api_secret and not access_token:
                st.markdown("---")
                st.write("**Manual OTP Login**")
                
                # Step 1: Request OTP
                if 'definedge_otp_token' not in st.session_state:
                    if st.button("Send OTP", use_container_width=True):
                        with st.spinner("Requesting OTP..."):
                            otp_token, msg = login_definedge_step1(api_token, api_secret)
                            if otp_token:
                                st.session_state['definedge_otp_token'] = otp_token
                                st.success("OTP Sent!")
                                time.sleep(1)
                                st.rerun()
                            else:
                                st.error(msg)
                
                # Step 2: Verify OTP
                else:
                    manual_otp = st.text_input("Enter 6-Digit OTP", max_chars=6)
                    col1, col2 = st.columns(2)
                    if col1.button("Verify OTP"):
                        with st.spinner("Logging in..."):
                            session_data, msg = login_definedge_step2(api_token, api_secret, st.session_state['definedge_otp_token'], manual_otp)
                            if session_data:
                                creds['definedge_session_key'] = session_data["api_session_key"]
                                creds['definedge_uid'] = session_data.get("uid", "")
                                creds['definedge_actid'] = session_data.get("actid", "")
                                creds['definedge_susertoken'] = session_data.get("susertoken", "")
                                save_api_creds(creds)
                                access_token = session_data["api_session_key"]
                                ws_creds = session_data
                                del st.session_state['definedge_otp_token']
                                st.success("Logged In!")
                                time.sleep(1)
                                st.rerun()
                            else:
                                st.error(msg)
                    if col2.button("Resend"):
                        del st.session_state['definedge_otp_token']
                        st.rerun()
                        
            elif access_token:
                st.success("Connected to Definedge ✅")
                if not ws_creds.get('susertoken'):
                    st.caption("ℹ️ Re-login once (Logout → Send OTP) to enable fast WebSocket LTP.")
                if st.button("Logout of Definedge", use_container_width=True):
                    creds['definedge_session_key'] = ''
                    creds['definedge_uid'] = ''
                    creds['definedge_actid'] = ''
                    creds['definedge_susertoken'] = ''
                    save_api_creds(creds)
                    st.rerun()
                
        expiry_type = st.radio("Select Expiry", ["Current Month", "Next Month"], index=0)
        target_expiry_idx = 0 if expiry_type == "Current Month" else 1

        st.markdown("---")
        st.header("Data Management")
        
        if st.button("⚡ Refresh LTP Now", use_container_width=True):
            st.session_state['force_refresh_ltp'] = True
            st.rerun()

        st.subheader("NSE Instrument JSON")
        if st.button("🔄 Download Latest"):
            try:
                with st.spinner("Downloading latest NSE.json from Upstox..."):
                    ok, msg = download_nse_json()
                if ok:
                    st.session_state['nse_json_checked_date'] = get_ist_now().strftime('%Y-%m-%d')
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
            except Exception as e:
                st.error(f"Error updating NSE.json: {e}")

        meta = load_meta()
        if 'NSE_JSON' in meta and os.path.exists(NSE_JSON_PATH):
            st.caption(f"📅 Data Date: {meta['NSE_JSON']}")

        today_ist = get_ist_now().date()

        def _render_manual_upload(target_key, uploader_label, uploader_key, success_label, accept_multiple=False):
            """Render a collapsed manual upload expander for a Bhavcopy field."""
            session_key = f"_last_upload_{uploader_key}"
            msg_key = f"_upload_msg_{uploader_key}"
            with st.expander("Manual Upload", expanded=False):
                if msg_key in st.session_state:
                    st.success(st.session_state.pop(msg_key))
                uploaded = st.file_uploader(
                    uploader_label,
                    type=['csv', 'zip'],
                    accept_multiple_files=accept_multiple,
                    key=uploader_key
                )
                if not uploaded:
                    st.session_state.pop(session_key, None)
                    return
                files = uploaded if isinstance(uploaded, list) else [uploaded]
                upload_sig = tuple(getattr(f, 'file_id', getattr(f, 'name', '')) for f in files)
                if st.session_state.get(session_key) == upload_sig:
                    return
                csv_bytes, csv_name = process_uploaded_files(uploaded)
                if csv_bytes:
                    with open(FILES[target_key], 'wb') as f:
                        f.write(csv_bytes)
                    if csv_name:
                        save_meta(target_key, csv_name)
                    st.session_state[session_key] = upload_sig
                    st.session_state[msg_key] = f"{success_label} updated from {csv_name or 'uploaded file'}!"
                    st.rerun()

        show_options_uploads = st.checkbox(
            "Options",
            value=False,
            key="chk_ctrl_options_uploads",
        )
        if show_options_uploads:
            # 1. Strike Selection (ATM)
            st.subheader("1. Strike Selection (ATM)")
            if "strike_nse_date_picker" not in st.session_state:
                default_strike_date = today_ist
                saved_strike = meta.get('Strike_Selection', '')
                if re.fullmatch(r'\d{4}-\d{2}-\d{2}', saved_strike):
                    try:
                        default_strike_date = min(datetime.strptime(saved_strike, '%Y-%m-%d').date(), today_ist)
                    except ValueError:
                        pass
                st.session_state["strike_nse_date_picker"] = default_strike_date

            sc_d, sc_b = st.columns([1.3, 1.0])
            strike_pick_date = sc_d.date_input("Select Date", max_value=today_ist, key="strike_nse_date_picker", label_visibility="collapsed")
            if sc_b.button("📥 Fetch", key="fetch_strike_nse_btn", use_container_width=True):
                with st.spinner("Fetching Strike Selection from NSE..."):
                    found_date, csv_bytes, csv_name = fetch_single_nse_bhavcopy(strike_pick_date)
                if csv_bytes:
                    with open(FILES['Strike_Selection'], 'wb') as f:
                        f.write(csv_bytes)
                    save_meta('Strike_Selection', csv_name)
                    if found_date != strike_pick_date:
                        st.success(f"Loaded {csv_name} (latest available before {strike_pick_date}).")
                    else:
                        st.success(f"Strike Selection updated for {csv_name}!")
                    st.rerun()
                else:
                    st.error(f"No NSE Bhavcopy found on or before {strike_pick_date}.")

            _render_manual_upload(
                'Strike_Selection',
                "Upload Strike Selection Bhavcopy (CSV/ZIP)",
                'strike_sel',
                "Strike Selection file"
            )

            meta = load_meta()
            if 'Strike_Selection' in meta and os.path.exists(FILES['Strike_Selection']):
                st.caption(f"📅 Data Date: {meta['Strike_Selection']}")

            # 2. Previous Day Bhavcopy
            st.subheader("2. Previous Day Bhavcopy")
            if "use_prev_bhav_check" not in st.session_state:
                st.session_state["use_prev_bhav_check"] = bool(meta.get("USE_PREV_BHAV", False))
            use_custom_prev_bhav = st.checkbox("Use separate Previous Day Bhavcopy", key="use_prev_bhav_check")
            if bool(use_custom_prev_bhav) != bool(meta.get("USE_PREV_BHAV", False)):
                save_meta("USE_PREV_BHAV", bool(use_custom_prev_bhav))
            
            if use_custom_prev_bhav:
                if "prev_nse_date_picker" not in st.session_state:
                    default_prev_date = today_ist - timedelta(days=1)
                    saved_prev = meta.get('Prev_Bhavcopy', '')
                    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', saved_prev):
                        try:
                            default_prev_date = min(datetime.strptime(saved_prev, '%Y-%m-%d').date(), today_ist)
                        except ValueError:
                            pass
                    st.session_state["prev_nse_date_picker"] = default_prev_date

                pc_d, pc_b = st.columns([1.3, 1.0])
                prev_pick_date = pc_d.date_input("Select Previous Date", max_value=today_ist, key="prev_nse_date_picker", label_visibility="collapsed")
                if pc_b.button("📥 Fetch", key="fetch_prev_nse_btn", use_container_width=True):
                    with st.spinner("Fetching Previous Day from NSE..."):
                        found_date, csv_bytes, csv_name = fetch_single_nse_bhavcopy(prev_pick_date)
                    if csv_bytes:
                        with open(FILES['Prev_Bhavcopy'], 'wb') as f:
                            f.write(csv_bytes)
                        save_meta('Prev_Bhavcopy', csv_name)
                        if found_date != prev_pick_date:
                            st.success(f"Loaded {csv_name} (latest available before {prev_pick_date}).")
                        else:
                            st.success(f"Previous Bhavcopy updated for {csv_name}!")
                        st.rerun()
                    else:
                        st.error(f"No NSE Bhavcopy found on or before {prev_pick_date}.")

                _render_manual_upload(
                    'Prev_Bhavcopy',
                    "Upload Previous Day Bhavcopy (CSV/ZIP)",
                    'prev_sel',
                    "Previous Bhavcopy file"
                )

                meta = load_meta()
                if 'Prev_Bhavcopy' in meta and os.path.exists(FILES['Prev_Bhavcopy']):
                    st.caption(f"📅 Data Date: {meta['Prev_Bhavcopy']}")
            else:
                st.info("Using Strike Selection (ATM) as Previous Day Bhavcopy.")

            # 3. Reference Bhavcopy
            st.subheader("3. Reference Bhavcopy")
            if "ref_nse_date_range_picker" not in st.session_state:
                found_ref_dates = re.findall(r'\d{4}-\d{2}-\d{2}', meta.get('Ref_Bhavcopy', ''))
                if found_ref_dates:
                    try:
                        parsed_dates = sorted(datetime.strptime(d, '%Y-%m-%d').date() for d in found_ref_dates)
                        default_ref_range = (min(parsed_dates[0], today_ist), min(parsed_dates[-1], today_ist))
                    except ValueError:
                        today_monday = today_ist - timedelta(days=today_ist.weekday())
                        default_ref_range = (today_monday - timedelta(days=7), today_monday - timedelta(days=3))
                else:
                    today_monday = today_ist - timedelta(days=today_ist.weekday())
                    default_ref_range = (today_monday - timedelta(days=7), today_monday - timedelta(days=3))
                st.session_state["ref_nse_date_range_picker"] = default_ref_range

            ref_picked_dates = st.date_input(
                "Select Date or Week Range (NSE)",
                max_value=today_ist,
                key="ref_nse_date_range_picker"
            )
            if st.button("📥 Fetch Range from NSE", key="fetch_ref_nse_btn", use_container_width=True):
                if isinstance(ref_picked_dates, (list, tuple)):
                    start_d = ref_picked_dates[0]
                    end_d = ref_picked_dates[1] if len(ref_picked_dates) > 1 else ref_picked_dates[0]
                else:
                    start_d = end_d = ref_picked_dates

                with st.spinner(f"Fetching Reference Bhavcopy ({start_d} to {end_d})..."):
                    csv_bytes, csv_name, err_msg = fetch_nse_bhavcopy_range(start_d, end_d)
                if csv_bytes:
                    with open(FILES['Ref_Bhavcopy'], 'wb') as f:
                        f.write(csv_bytes)
                    save_meta('Ref_Bhavcopy', csv_name)
                    st.success(f"Reference updated: {csv_name}")
                    st.rerun()
                else:
                    st.error(err_msg)

            _render_manual_upload(
                'Ref_Bhavcopy',
                "Upload Reference Bhavcopy (Multiple CSVs or ZIP)",
                'wh_sel',
                "Reference file",
                accept_multiple=True
            )

            meta = load_meta()
            if 'Ref_Bhavcopy' in meta and os.path.exists(FILES['Ref_Bhavcopy']):
                st.caption(f"📅 Data Date: {meta['Ref_Bhavcopy']}")

        show_spot_uploads = st.checkbox(
            "Spot",
            value=False,
            key="chk_ctrl_spot_uploads",
        )
        if show_spot_uploads:
            # 1. Equity (CM) Bhavcopy (Daily EOD CM - used as default Previous Day CM Bhavcopy for %P)
            st.subheader("1. Equity (CM) Bhavcopy")
            if "cm_daily_nse_date_picker" not in st.session_state:
                default_cm_daily_date = today_ist
                saved_cm_daily = meta.get('CM_Daily_Bhavcopy', '')
                if re.fullmatch(r'\d{4}-\d{2}-\d{2}', saved_cm_daily):
                    try:
                        default_cm_daily_date = min(datetime.strptime(saved_cm_daily, '%Y-%m-%d').date(), today_ist)
                    except ValueError:
                        pass
                st.session_state["cm_daily_nse_date_picker"] = default_cm_daily_date

            cmd_d, cmd_b = st.columns([1.3, 1.0])
            cm_daily_pick_date = cmd_d.date_input("Select CM Date", max_value=today_ist, key="cm_daily_nse_date_picker", label_visibility="collapsed")
            if cmd_b.button("📥 Fetch", key="fetch_cm_daily_nse_btn", use_container_width=True):
                with st.spinner("Fetching Equity (CM) Bhavcopy from NSE..."):
                    found_date, csv_bytes, csv_name = fetch_single_nse_bhavcopy(
                        cm_daily_pick_date,
                        url_template=NSE_CM_BHAV_URL_TEMPLATE,
                        cache_dir=BHAV_CM_CACHE_DIR,
                    )
                if csv_bytes:
                    with open(FILES['CM_Daily_Bhavcopy'], 'wb') as f:
                        f.write(csv_bytes)
                    save_meta('CM_Daily_Bhavcopy', csv_name)
                    if found_date != cm_daily_pick_date:
                        st.success(f"Loaded {csv_name} (latest available before {cm_daily_pick_date}).")
                    else:
                        st.success(f"Equity (CM) Bhavcopy updated for {csv_name}!")
                    st.rerun()
                else:
                    st.error(f"No NSE CM Bhavcopy found on or before {cm_daily_pick_date}.")

            _render_manual_upload(
                'CM_Daily_Bhavcopy',
                "Upload Equity (CM) Bhavcopy (CSV/ZIP)",
                'cm_daily_sel',
                "Equity (CM) Bhavcopy"
            )

            meta = load_meta()
            if 'CM_Daily_Bhavcopy' in meta and os.path.exists(FILES['CM_Daily_Bhavcopy']):
                st.caption(f"📅 CM Data: {meta['CM_Daily_Bhavcopy']}")

            # 2. CM Previous Day Bhavcopy
            st.subheader("2. CM Previous Day Bhavcopy")
            if "use_cm_prev_bhav_check" not in st.session_state:
                st.session_state["use_cm_prev_bhav_check"] = bool(meta.get("USE_CM_PREV_BHAV", False))
            use_custom_cm_prev_bhav = st.checkbox("Use separate Previous Day CM Bhavcopy", key="use_cm_prev_bhav_check")
            if bool(use_custom_cm_prev_bhav) != bool(meta.get("USE_CM_PREV_BHAV", False)):
                save_meta("USE_CM_PREV_BHAV", bool(use_custom_cm_prev_bhav))

            if use_custom_cm_prev_bhav:
                if "cm_prev_nse_date_picker" not in st.session_state:
                    default_cm_prev_date = today_ist - timedelta(days=1)
                    saved_cm_prev = meta.get('CM_Prev_Bhavcopy', '')
                    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', saved_cm_prev):
                        try:
                            default_cm_prev_date = min(datetime.strptime(saved_cm_prev, '%Y-%m-%d').date(), today_ist)
                        except ValueError:
                            pass
                    st.session_state["cm_prev_nse_date_picker"] = default_cm_prev_date

                cmp_d, cmp_b = st.columns([1.3, 1.0])
                cm_prev_pick_date = cmp_d.date_input("Select CM Previous Date", max_value=today_ist, key="cm_prev_nse_date_picker", label_visibility="collapsed")
                if cmp_b.button("📥 Fetch", key="fetch_cm_prev_nse_btn", use_container_width=True):
                    with st.spinner("Fetching CM Previous Day from NSE..."):
                        found_date, csv_bytes, csv_name = fetch_single_nse_bhavcopy(
                            cm_prev_pick_date,
                            url_template=NSE_CM_BHAV_URL_TEMPLATE,
                            cache_dir=BHAV_CM_CACHE_DIR,
                        )
                    if csv_bytes:
                        with open(FILES['CM_Prev_Bhavcopy'], 'wb') as f:
                            f.write(csv_bytes)
                        save_meta('CM_Prev_Bhavcopy', csv_name)
                        if found_date != cm_prev_pick_date:
                            st.success(f"Loaded {csv_name} (latest available before {cm_prev_pick_date}).")
                        else:
                            st.success(f"CM Previous Day updated for {csv_name}!")
                        st.rerun()
                    else:
                        st.error(f"No NSE CM Bhavcopy found on or before {cm_prev_pick_date}.")

                _render_manual_upload(
                    'CM_Prev_Bhavcopy',
                    "Upload CM Previous Day Bhavcopy (CSV/ZIP)",
                    'cm_prev_sel',
                    "CM Previous Bhavcopy"
                )

                meta = load_meta()
                if 'CM_Prev_Bhavcopy' in meta and os.path.exists(FILES['CM_Prev_Bhavcopy']):
                    st.caption(f"📅 CM Prev Data: {meta['CM_Prev_Bhavcopy']}")
            else:
                st.info("Using Equity (CM) Bhavcopy as Previous Day CM Bhavcopy.")

            # 3. CM Reference Bhavcopy
            st.subheader("3. CM Reference Bhavcopy")
            if "cm_nse_date_range_picker" not in st.session_state:
                found_cm_dates = re.findall(r'\d{4}-\d{2}-\d{2}', meta.get('CM_Bhavcopy', ''))
                if found_cm_dates:
                    try:
                        parsed_cm_dates = sorted(datetime.strptime(d, '%Y-%m-%d').date() for d in found_cm_dates)
                        default_cm_range = (min(parsed_cm_dates[0], today_ist), min(parsed_cm_dates[-1], today_ist))
                    except ValueError:
                        today_monday = today_ist - timedelta(days=today_ist.weekday())
                        default_cm_range = (today_monday - timedelta(days=7), today_monday - timedelta(days=3))
                else:
                    today_monday = today_ist - timedelta(days=today_ist.weekday())
                    default_cm_range = (today_monday - timedelta(days=7), today_monday - timedelta(days=3))
                st.session_state["cm_nse_date_range_picker"] = default_cm_range

            cm_picked_dates = st.date_input(
                "Select Date or Week Range (NSE CM)",
                max_value=today_ist,
                key="cm_nse_date_range_picker"
            )
            if st.button("📥 Fetch CM Range from NSE", key="fetch_cm_nse_btn", use_container_width=True):
                if isinstance(cm_picked_dates, (list, tuple)):
                    cm_start_d = cm_picked_dates[0]
                    cm_end_d = cm_picked_dates[1] if len(cm_picked_dates) > 1 else cm_picked_dates[0]
                else:
                    cm_start_d = cm_end_d = cm_picked_dates

                with st.spinner(f"Fetching CM Reference Bhavcopy ({cm_start_d} to {cm_end_d})..."):
                    csv_bytes, csv_name, err_msg = fetch_nse_bhavcopy_range(
                        cm_start_d,
                        cm_end_d,
                        url_template=NSE_CM_BHAV_URL_TEMPLATE,
                        cache_dir=BHAV_CM_CACHE_DIR,
                    )
                if csv_bytes:
                    with open(FILES['CM_Bhavcopy'], 'wb') as f:
                        f.write(csv_bytes)
                    save_meta('CM_Bhavcopy', csv_name)
                    st.success(f"CM Reference updated: {csv_name}")
                    st.rerun()
                else:
                    st.error(err_msg)

            _render_manual_upload(
                'CM_Bhavcopy',
                "Upload CM Reference Bhavcopy (Multiple CSVs or ZIP)",
                'cm_sel',
                "CM Reference Bhavcopy",
                accept_multiple=True
            )

            meta = load_meta()
            if 'CM_Bhavcopy' in meta and os.path.exists(FILES['CM_Bhavcopy']):
                st.caption(f"📅 CM Ref Data: {meta['CM_Bhavcopy']}")

        st.markdown("---")
        st.header("Auto Refresh")
        auto_refresh = st.checkbox("Enable Auto-Refresh", value=True)
        refresh_interval = st.slider("Refresh Interval (seconds)", min_value=5, max_value=60, value=30)

ensure_fresh_nse_json()
nse_json_df = load_nse_json()
nse_eq_df = load_nse_eq_json()

if not nse_json_df.empty:
    run_every = refresh_interval if auto_refresh else None
    strike_file = FILES.get('Strike_Selection') if os.path.exists(FILES.get('Strike_Selection', '')) else None
    meta_now = load_meta()

    use_custom_prev = st.session_state.get("use_prev_bhav_check", bool(meta_now.get("USE_PREV_BHAV", False)))
    if use_custom_prev:
        prev_file_path = FILES.get('Prev_Bhavcopy') if os.path.exists(FILES.get('Prev_Bhavcopy', '')) else None
    else:
        prev_file_path = strike_file

    has_ref_bhav = os.path.exists(FILES['Ref_Bhavcopy'])
    has_cm_bhav = os.path.exists(FILES['CM_Bhavcopy'])

    df_wh = pd.DataFrame()
    target_exp = None
    if has_ref_bhav:
        df_wh, target_exp, all_exps = process_bhavcopy(
            FILES['Ref_Bhavcopy'],
            nse_json_df,
            target_expiry_index=target_expiry_idx,
            strike_bhav_file=strike_file,
            prev_bhav_file=prev_file_path
        )

    if target_exp is None and 'expiry_dt' in nse_json_df.columns:
        today_dt = pd.Timestamp(get_ist_now().date())
        future_exps = sorted(nse_json_df.loc[nse_json_df['expiry_dt'] >= today_dt, 'expiry_dt'].dropna().unique())
        if future_exps:
            target_exp = future_exps[min(target_expiry_idx, len(future_exps) - 1)]

    pre_seg = st.session_state.get("active_segment_ctrl", "⚡ Options")
    pre_active_segment = "Spot" if pre_seg == "📈 Spot" else "Options"

    if api_provider == "Upstox" or access_token:
        render_header(
            target_exp,
            provider=api_provider,
            is_live=bool(access_token),
            active_segment=pre_active_segment,
        )

        seg_val = st.radio(
            "Segment",
            options=["⚡ Options", "📈 Spot"],
            index=0,
            horizontal=True,
            key="active_segment_ctrl",
            label_visibility="collapsed",
        )
        active_segment = "Spot" if seg_val == "📈 Spot" else "Options"

        render_filter_sidebar(active_segment=active_segment)

        if active_segment == "Options":
            if has_ref_bhav:
                data_context_key = (
                    "Options",
                    target_expiry_idx,
                    strike_file,
                    prev_file_path,
                    os.path.getmtime(FILES['Ref_Bhavcopy']),
                    api_provider,
                    access_token,
                )
                if st.session_state.get('_data_context_key') != data_context_key:
                    st.session_state['_data_context_key'] = data_context_key
                    st.session_state['_need_ltp_fetch'] = True
                if st.session_state.pop('force_refresh_ltp', False):
                    st.session_state['_need_ltp_fetch'] = True
                st.session_state['_outer_ran'] = True

                @st.fragment(run_every=run_every)
                def show_option_dashboard():
                    outer_ran = st.session_state.pop('_outer_ran', False)
                    need_fetch = st.session_state.pop('_need_ltp_fetch', False)
                    should_fetch_live = need_fetch or (not outer_ran)
                    display_option_chain(
                        df_wh,
                        access_token,
                        api_provider=api_provider,
                        client_id=client_id,
                        ws_creds=ws_creds,
                        filters=st.session_state.get("saved_filters", dict(DEFAULT_FILTERS)),
                        fetch_live=should_fetch_live,
                    )

                show_option_dashboard()
            else:
                st.warning("Bhavcopy file not found. Check 'Options' in the Control Panel to fetch or upload '3. Reference Bhavcopy'.")
        else:
            if has_cm_bhav:
                cm_daily_file = FILES['CM_Daily_Bhavcopy'] if os.path.exists(FILES['CM_Daily_Bhavcopy']) else None
                use_custom_cm_prev = st.session_state.get("use_cm_prev_bhav_check", bool(meta_now.get("USE_CM_PREV_BHAV", False)))
                if use_custom_cm_prev:
                    cm_prev_file = FILES['CM_Prev_Bhavcopy'] if os.path.exists(FILES['CM_Prev_Bhavcopy']) else None
                else:
                    cm_prev_file = cm_daily_file
                df_spot = process_cm_bhavcopy(FILES['CM_Bhavcopy'], nse_json_df, nse_eq_df, prev_cm_file=cm_prev_file)
                cm_prev_mtime = os.path.getmtime(cm_prev_file) if cm_prev_file else 0
                data_context_key = (
                    "Spot",
                    os.path.getmtime(FILES['CM_Bhavcopy']),
                    cm_prev_mtime,
                    api_provider,
                    access_token,
                )
                if st.session_state.get('_data_context_key') != data_context_key:
                    st.session_state['_data_context_key'] = data_context_key
                    st.session_state['_need_ltp_fetch'] = True
                if st.session_state.pop('force_refresh_ltp', False):
                    st.session_state['_need_ltp_fetch'] = True
                st.session_state['_outer_ran'] = True

                @st.fragment(run_every=run_every)
                def show_spot_dashboard():
                    outer_ran = st.session_state.pop('_outer_ran', False)
                    need_fetch = st.session_state.pop('_need_ltp_fetch', False)
                    should_fetch_live = need_fetch or (not outer_ran)
                    display_spot_chain(
                        df_spot,
                        access_token,
                        api_provider=api_provider,
                        client_id=client_id,
                        ws_creds=ws_creds,
                        filters=st.session_state.get("saved_filters", dict(DEFAULT_FILTERS)),
                        fetch_live=should_fetch_live,
                    )

                show_spot_dashboard()
            else:
                st.warning("CM Reference Bhavcopy not found. Check 'Spot' in the Control Panel to fetch or upload '3. CM Reference Bhavcopy'.")
    else:
        render_header(
            target_exp,
            provider=api_provider,
            is_live=False,
            active_segment=pre_active_segment,
        )
        if api_provider == "AliceBlue":
            st.info("🔐 Please enter your AliceBlue App Key & API Secret in the sidebar and login with AliceBlue.")
        else:
            st.info("🔐 Please enter your Definedge API Token & Secret and complete OTP login in the sidebar.")
else:
    if api_provider == "Upstox" or access_token:
        render_header(provider=api_provider, is_live=bool(access_token))
    st.error("Critical Error: NSE.json could not be loaded.")
