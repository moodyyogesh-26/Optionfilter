import streamlit as st
import pandas as pd
import requests
import math
import os
import time
import gzip
import pickle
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
from urllib.parse import parse_qs, quote, urlparse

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
    .st-key-side_hdr_row_spot,
    .st-key-side_hdr_row_hawkeye {{
        display: flex !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        gap: 8px !important;
        margin-bottom: -3px !important;
    }}
    .st-key-side_hdr_row_ce > [data-testid="stElementContainer"]:first-child,
    .st-key-side_hdr_row_pe > [data-testid="stElementContainer"]:first-child,
    .st-key-side_hdr_row_spot > [data-testid="stElementContainer"]:first-child,
    .st-key-side_hdr_row_hawkeye > [data-testid="stElementContainer"]:first-child {{
        flex: 1 1 0% !important;
        width: auto !important;
        min-width: 0 !important;
        margin: 0 !important;
    }}
    .st-key-side_hdr_row_ce [data-testid="stMarkdown"],
    .st-key-side_hdr_row_pe [data-testid="stMarkdown"],
    .st-key-side_hdr_row_spot [data-testid="stMarkdown"],
    .st-key-side_hdr_row_hawkeye [data-testid="stMarkdown"],
    .st-key-side_hdr_row_ce [data-testid="stMarkdown"] > div,
    .st-key-side_hdr_row_pe [data-testid="stMarkdown"] > div,
    .st-key-side_hdr_row_spot [data-testid="stMarkdown"] > div,
    .st-key-side_hdr_row_hawkeye [data-testid="stMarkdown"] > div,
    .st-key-side_hdr_row_ce [data-testid="stMarkdownContainer"],
    .st-key-side_hdr_row_pe [data-testid="stMarkdownContainer"],
    .st-key-side_hdr_row_spot [data-testid="stMarkdownContainer"],
    .st-key-side_hdr_row_hawkeye [data-testid="stMarkdownContainer"] {{
        width: 100% !important;
        margin: 0 !important;
        padding: 0 !important;
    }}
    .st-key-side_hdr_row_ce > [data-testid="stElementContainer"]:last-child,
    .st-key-side_hdr_row_pe > [data-testid="stElementContainer"]:last-child,
    .st-key-side_hdr_row_spot > [data-testid="stElementContainer"]:last-child,
    .st-key-side_hdr_row_hawkeye > [data-testid="stElementContainer"]:last-child,
    .st-key-side_hdr_row_ce div[data-testid="stDownloadButton"],
    .st-key-side_hdr_row_pe div[data-testid="stDownloadButton"],
    .st-key-side_hdr_row_spot div[data-testid="stDownloadButton"],
    .st-key-side_hdr_row_hawkeye div[data-testid="stDownloadButton"] {{
        flex: 0 0 auto !important;
        width: auto !important;
        margin: 0 !important;
    }}
    .st-key-side_hdr_row_ce div[data-testid="stDownloadButton"] button:not([hidden]),
    .st-key-side_hdr_row_pe div[data-testid="stDownloadButton"] button:not([hidden]),
    .st-key-side_hdr_row_spot div[data-testid="stDownloadButton"] button:not([hidden]),
    .st-key-side_hdr_row_hawkeye div[data-testid="stDownloadButton"] button:not([hidden]) {{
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

    subtitle = "Smart Money Level &amp; Momentum Scanner · Real-Time ATM CE/PE, Spot &amp; HawkEye"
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
    """Fetch a single trading day's NSE UDiFF Bhavcopy CSV bytes (checking local + sibling Q-Trend/JSTT caches)."""
    if isinstance(target_date, datetime):
        target_date = target_date.date()

    date_iso = target_date.strftime('%Y-%m-%d')
    cache_path = os.path.join(cache_dir, f"{date_iso}.csv")
    if os.path.exists(cache_path) and os.path.getsize(cache_path) > 0:
        with open(cache_path, 'rb') as f:
            return f.read(), date_iso

    sub_name = os.path.basename(os.path.normpath(cache_dir))
    app_root = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
    for sib_app in ("Q-Trendfilter", "JSTT-Scanner"):
        sib_path = os.path.normpath(os.path.join(app_root, "..", sib_app, "data", sub_name, f"{date_iso}.csv"))
        try:
            if os.path.exists(sib_path) and os.path.getsize(sib_path) > 0:
                with open(sib_path, 'rb') as sfh:
                    raw_b = sfh.read()
                os.makedirs(cache_dir, exist_ok=True)
                with open(cache_path, 'wb') as lfh:
                    lfh.write(raw_b)
                return raw_b, date_iso
        except Exception:
            pass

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

NSE_PARSED_CACHE = os.path.join("data", "_nse_parsed.pkl")
_NSE_KEEP_COLS = [
    "segment", "instrument_key", "exchange_token", "trading_symbol",
    "underlying_symbol", "strike_price", "instrument_type", "expiry", "lot_size",
]
_FO_USECOLS = {
    "FinInstrmTp", "TckrSymb", "XpryDt", "ClsPric", "StrkPric",
    "OptnTp", "HghPric", "LwPric", "LastPric", "FinInstrmNm", "TradDt",
}
_CM_USECOLS = {
    "TckrSymb", "SctySrs", "ClsPric", "HghPric", "LwPric",
    "LastPric", "PrvsClsgPric", "TradDt", "ISIN",
}

def _file_sig(path):
    """Fast (path, mtime_ns, size) signature for Streamlit cache invalidation."""
    if not path or not os.path.exists(path):
        return None
    try:
        stt = os.stat(path)
        return (str(path), stt.st_mtime_ns, stt.st_size)
    except OSError:
        return None

@st.cache_data(show_spinner=False)
def _load_nse_raw():
    if os.path.exists(NSE_JSON_PATH):
        sig = _file_sig(NSE_JSON_PATH)
        # Fast binary pickle sidecar (~0.08s vs ~1.5s JSON parse)
        if sig and os.path.exists(NSE_PARSED_CACHE):
            try:
                with open(NSE_PARSED_CACHE, "rb") as pf:
                    cached = pickle.load(pf)
                if isinstance(cached, dict) and cached.get("sig") == sig:
                    return cached["df"]
            except Exception:
                pass
        try:
            df = pd.read_json(NSE_JSON_PATH)
            keep = [c for c in _NSE_KEEP_COLS if c in df.columns]
            if keep:
                df = df[keep].copy()
            try:
                os.makedirs(os.path.dirname(NSE_PARSED_CACHE), exist_ok=True)
                with open(NSE_PARSED_CACHE, "wb") as pf:
                    pickle.dump({"sig": sig, "df": df}, pf)
            except Exception:
                pass
            return df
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

@st.cache_data(show_spinner=False)
def _process_bhavcopy_cached(bhav_sig, strike_sig, prev_sig, nse_sig, _df_json, target_expiry_index=0):
    if not bhav_sig:
        return pd.DataFrame(), None, []
    bhav_file = bhav_sig[0]
    strike_bhav_file = strike_sig[0] if strike_sig else None
    prev_bhav_file = prev_sig[0] if prev_sig else None
    df_json = _df_json
    try:
        df_bhav = pd.read_csv(bhav_file, usecols=lambda c: c in _FO_USECOLS)
        
        required_cols = ['FinInstrmTp', 'TckrSymb', 'XpryDt', 'ClsPric', 'StrkPric', 'OptnTp', 'HghPric', 'LwPric', 'LastPric']
        if not all(col in df_bhav.columns for col in required_cols):
            st.error(f"Uploaded file missing required columns: {required_cols}")
            return pd.DataFrame(), None, []

        df_selection = df_bhav
        if strike_bhav_file and os.path.exists(strike_bhav_file):
            try:
                df_strike = pd.read_csv(strike_bhav_file, usecols=lambda c: c in _FO_USECOLS)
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
                df_prev = pd.read_csv(prev_bhav_file, usecols=lambda c: c in _FO_USECOLS)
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

def process_bhavcopy(bhav_file, df_json, target_expiry_index=0, strike_bhav_file=None, prev_bhav_file=None):
    return _process_bhavcopy_cached(
        _file_sig(bhav_file),
        _file_sig(strike_bhav_file),
        _file_sig(prev_bhav_file),
        _file_sig(NSE_JSON_PATH),
        df_json,
        int(target_expiry_index),
    )

@st.cache_data(show_spinner=False)
def _process_cm_bhavcopy_cached(cm_sig, prev_cm_sig, nse_sig, _df_fo_json, _df_eq_json):
    """Aggregate NSE CM Reference Bhavcopy for H/C/L and merge Previous Day CM Bhavcopy for %P."""
    if not cm_sig:
        return pd.DataFrame()
    cm_bhav_file = cm_sig[0]
    prev_cm_file = prev_cm_sig[0] if prev_cm_sig else None
    df_fo_json = _df_fo_json
    df_eq_json = _df_eq_json
    try:
        df_cm = pd.read_csv(cm_bhav_file, usecols=lambda c: c in _CM_USECOLS)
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
                df_cm_prev = pd.read_csv(prev_cm_file, usecols=lambda c: c in _CM_USECOLS)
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

def process_cm_bhavcopy(cm_bhav_file, df_fo_json, df_eq_json, prev_cm_file=None):
    return _process_cm_bhavcopy_cached(
        _file_sig(cm_bhav_file),
        _file_sig(prev_cm_file),
        _file_sig(NSE_JSON_PATH),
        df_fo_json,
        df_eq_json,
    )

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

# =====================================================================
# OHLCV CANDLE CACHE, RESAMPLER & MULTI-BROKER FETCH (HOVER CHARTS)
# =====================================================================
_APP_DIR = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
CANDLE_CACHE_DIR = os.path.join("data", "candle_cache")
_SIBLING_CANDLE_DIRS = [
    d for d in (
        os.path.normpath(os.path.join(_APP_DIR, "..", "Q-Trendfilter", "data", "candle_cache")),
        os.path.normpath(os.path.join(_APP_DIR, "..", "JSTT-Scanner", "data", "candle_cache")),
    )
    if os.path.isdir(d)
]
_OHLCV_COLS = ["timestamp", "open", "high", "low", "close", "volume"]

def _candle_cache_path(provider, scan_tf, key, base_dir=CANDLE_CACHE_DIR):
    safe_key = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(key))
    sub = os.path.join(base_dir, str(provider).lower(), str(scan_tf))
    return os.path.join(sub, f"{safe_key}.pkl")

def _last_expected_trading_date_str(now_ist):
    d = now_ist.date()
    hm = (now_ist.hour, now_ist.minute)
    if d.weekday() == 5:
        d = d - timedelta(days=1)
    elif d.weekday() == 6:
        d = d - timedelta(days=2)
    elif d.weekday() == 0 and hm < (9, 15):
        d = d - timedelta(days=3)
    elif hm < (9, 15):
        d = d - timedelta(days=1)
    return d.strftime("%Y-%m-%d")

def _unwrap_candle_payload(obj, now_ist, expected_date, today_str, hm):
    """Normalize both JSTT DataFrame pickles and Q-Trendfilter dict pickles cleanly."""
    if isinstance(obj, dict):
        if bool(obj.get("empty", False)):
            saved_at = float(obj.get("saved_at", 0.0) or 0.0)
            if saved_at > 0:
                saved_ist = datetime.fromtimestamp(saved_at, IST)
                closed_now = (now_ist.weekday() >= 5) or hm < (9, 15) or hm >= (15, 40)
                if closed_now and saved_ist.strftime("%Y-%m-%d") >= expected_date:
                    return pd.DataFrame(columns=_OHLCV_COLS), True
                if not closed_now and saved_ist.strftime("%Y-%m-%d") == today_str and (now_ist.timestamp() - saved_at) < 900:
                    return pd.DataFrame(columns=_OHLCV_COLS), True
            return None, False
        df = obj.get("df")
        saved_at = float(obj.get("saved_at", 0.0) or 0.0)
        saved_lb = int(obj.get("lookback", 0) or 0)
        mtime_ist = datetime.fromtimestamp(saved_at, IST) if saved_at > 0 else None
    else:
        df = obj
        saved_lb = 999
        mtime_ist = None

    if df is None or not isinstance(df, pd.DataFrame) or df.empty:
        return None, False
    if "timestamp" not in df.columns and isinstance(df.index, pd.DatetimeIndex):
        df = df.reset_index().rename(columns={df.index.name or "index": "timestamp"})
    if "timestamp" not in df.columns:
        return None, False
    return (df, saved_lb, mtime_ist), False

def _load_disk_candle_status(provider, scan_tf, key, min_lookback_days=14, allow_stale=False):
    """Load cached OHLCV DataFrame across local & sibling caches, returning (df, status: fresh|delta|miss)."""
    now_ist = get_ist_now()
    exp_date = _last_expected_trading_date_str(now_ist)
    today_str = now_ist.strftime("%Y-%m-%d")
    hm = (now_ist.hour, now_ist.minute)
    closed_now = (now_ist.weekday() >= 5) or hm < (9, 15) or hm >= (15, 40)

    candidates = [_candle_cache_path(provider, scan_tf, key, CANDLE_CACHE_DIR)]
    for sib_dir in _SIBLING_CANDLE_DIRS:
        candidates.append(_candle_cache_path(provider, scan_tf, key, sib_dir))

    stale_candidate = None
    delta_candidate = None
    for path in candidates:
        if not os.path.exists(path):
            continue
        try:
            file_mtime_ist = datetime.fromtimestamp(os.path.getmtime(path), IST)
            with open(path, "rb") as fh:
                obj = pickle.load(fh)
            unwrapped, is_empty_fresh = _unwrap_candle_payload(obj, now_ist, exp_date, today_str, hm)
            if is_empty_fresh:
                return unwrapped, "fresh"
            if unwrapped is None:
                continue
            df, saved_lb, payload_mtime_ist = unwrapped
            mtime_ist = payload_mtime_ist or file_mtime_ist
            if allow_stale:
                return df, "fresh"
            if saved_lb < max(10, int(min_lookback_days) - 4):
                stale_candidate = stale_candidate or df
                continue

            latest_ts = pd.to_datetime(df["timestamp"].iloc[-1])
            if latest_ts.tzinfo is None:
                latest_ts = latest_ts.tz_localize(IST)
            else:
                latest_ts = latest_ts.tz_convert(IST)
            first_ts = pd.to_datetime(df["timestamp"].iloc[0])
            if first_ts.tzinfo is None:
                first_ts = first_ts.tz_localize(IST)
            else:
                first_ts = first_ts.tz_convert(IST)

            span_days = (now_ist.date() - first_ts.date()).days
            if span_days < max(7, min_lookback_days - 5):
                stale_candidate = stale_candidate or df
                continue

            latest_date = latest_ts.strftime("%Y-%m-%d")
            saved_date = mtime_ist.strftime("%Y-%m-%d")
            if closed_now:
                if latest_date >= exp_date and (saved_date > exp_date or (saved_date == exp_date and ((mtime_ist.hour, mtime_ist.minute) >= (15, 31) or now_ist.date() > mtime_ist.date()))):
                    return df, "fresh"
                if (now_ist - mtime_ist).total_seconds() <= 480:
                    return df, "fresh"
                delta_candidate = delta_candidate or df
                continue

            # Market is open now: check if recently updated (<= 8m) else mark delta-refreshable
            if (now_ist - mtime_ist).total_seconds() <= 480 and latest_date >= exp_date:
                return df, "fresh"
            prev_td = (now_ist.date() - timedelta(days=3 if now_ist.weekday() == 0 else 1)).strftime("%Y-%m-%d")
            if saved_date == today_str or saved_date >= prev_td or latest_date >= prev_td:
                delta_candidate = delta_candidate or df
                continue
            stale_candidate = stale_candidate or df
        except Exception:
            continue

    if allow_stale:
        return stale_candidate, ("fresh" if stale_candidate is not None else "miss")
    if delta_candidate is not None:
        return delta_candidate, "delta"
    return None, "miss"

def _load_disk_candle(provider, scan_tf, key, min_lookback_days=14, allow_stale=False):
    """Load cached OHLCV DataFrame from local or sibling Q-Trend/JSTT candle caches if fresh."""
    df, status = _load_disk_candle_status(provider, scan_tf, key, min_lookback_days=min_lookback_days, allow_stale=allow_stale)
    if status == "fresh" and df is not None and not df.empty:
        return df
    return None

def _save_disk_candle(provider, scan_tf, key, df):
    if df is None or df.empty:
        return
    try:
        path = _candle_cache_path(provider, scan_tf, key)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp_path = f"{path}.{os.getpid()}.{time.monotonic_ns()}.tmp"
        with open(tmp_path, "wb") as fh:
            pickle.dump(df, fh, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp_path, path)
    except Exception:
        pass

def resample_ohlcv(df, target_tf):
    """Resample IST OHLCV candles aligned to 09:15 IST session open."""
    if df is None or df.empty:
        return pd.DataFrame(columns=_OHLCV_COLS)

    out = df.copy()
    if "volume" not in out.columns:
        out["volume"] = 0.0
    out["volume"] = pd.to_numeric(out["volume"], errors="coerce").fillna(0.0)
    ts = pd.to_datetime(out["timestamp"])
    if ts.dt.tz is None:
        ts = ts.dt.tz_localize(IST)
    else:
        ts = ts.dt.tz_convert(IST)
    out["timestamp"] = ts
    out = out.sort_values("timestamp").drop_duplicates(subset=["timestamp"], keep="last").set_index("timestamp")

    tf_u = str(target_tf).upper().strip()
    if tf_u in ("D", "1D"):
        res = out.resample("1D").agg({
            "open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"
        }).dropna(subset=["open", "high", "low", "close"])
        return res.reset_index()[_OHLCV_COLS]

    hhmm = out.index.hour * 100 + out.index.minute
    out = out[(hhmm >= 915) & (hhmm <= 1529)]
    if out.empty:
        return pd.DataFrame(columns=_OHLCV_COLS)

    tf_min = int(tf_u)
    if tf_min == 1:
        return out.reset_index()[_OHLCV_COLS]

    parts = []
    for _, day_df in out.groupby(out.index.date):
        base = day_df.index[0].replace(hour=9, minute=15, second=0, microsecond=0)
        elapsed_min = ((day_df.index - base).total_seconds() // 60).astype(int)
        bucket = (elapsed_min // tf_min) * tf_min
        bucket_ts = base + pd.to_timedelta(bucket, unit="m")
        grouped = day_df.assign(_b=bucket_ts).groupby("_b").agg({
            "open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"
        })
        grouped.index.name = "timestamp"
        parts.append(grouped)

    if not parts:
        return pd.DataFrame(columns=_OHLCV_COLS)
    return pd.concat(parts).sort_index().reset_index()[_OHLCV_COLS]

def _http_get_with_retry(session, url, headers=None, timeout=10):
    """GET with brief backoff on HTTP 429 rate-limits."""
    for attempt in range(3):
        res = session.get(url, headers=headers, timeout=timeout)
        if res.status_code != 429:
            return res
        time.sleep(0.35 * (attempt + 1))
    return res

def _filter_intraday_session(df, tf_label):
    """Keep strictly regular NSE intraday candles (09:15-15:29 IST), excluding 15:30 closing ticks."""
    if df is None or df.empty or str(tf_label).upper().strip() in ("D", "1D"):
        return df
    ts = pd.to_datetime(df["timestamp"])
    if ts.dt.tz is None:
        ts = ts.dt.tz_localize(IST)
    else:
        ts = ts.dt.tz_convert(IST)
    hhmm = ts.dt.hour * 100 + ts.dt.minute
    out = df[(hhmm >= 915) & (hhmm <= 1529)].copy()
    if out.empty:
        return pd.DataFrame(columns=_OHLCV_COLS)
    out["timestamp"] = ts.loc[out.index]
    return out.sort_values("timestamp").drop_duplicates(subset=["timestamp"], keep="last").reset_index(drop=True)[_OHLCV_COLS]

def _hover_lookback_days(scan_tf):
    """Return calendar lookback days needed to span Previous Week + Current Week for Previous Levels."""
    tf_u = str(scan_tf).upper().strip()
    if tf_u in ("D", "1D"):
        return 190
    if tf_u in ("120", "240"):
        return 60
    if tf_u in ("30", "60"):
        return 35
    if tf_u in ("1", "2", "3"):
        return 12
    return 18

def fetch_candles_upstox(instrument_key, scan_tf, access_token, lookback_days=18, session=None, intraday_only=False):
    """Fetch OHLCV candles from Upstox v3 historical + intraday endpoints (supports all TFs + delta mode)."""
    if not access_token or not instrument_key:
        return pd.DataFrame(columns=_OHLCV_COLS)

    tf_u = str(scan_tf).upper().strip()
    unit_map = {
        "1": ("minutes", "1"),
        "2": ("minutes", "2"),
        "3": ("minutes", "3"),
        "5": ("minutes", "5"),
        "10": ("minutes", "10"),
        "15": ("minutes", "15"),
        "30": ("minutes", "30"),
        "60": ("hours", "1"),
        "120": ("hours", "1"),
        "240": ("hours", "1"),
        "D": ("days", "1"),
        "1D": ("days", "1"),
    }
    unit, interval = unit_map.get(tf_u, ("minutes", "15"))

    now_ist = get_ist_now()
    to_date = now_ist.strftime("%Y-%m-%d")
    from_date = (now_ist - timedelta(days=int(lookback_days))).strftime("%Y-%m-%d")
    encoded_key = quote(str(instrument_key).strip(), safe="")
    headers = {"Accept": "application/json", "Authorization": f"Bearer {access_token}"}

    own_session = session is None
    if own_session:
        session = requests.Session()

    rows = []
    is_closed = (now_ist.weekday() >= 5) or (now_ist.hour, now_ist.minute) < (9, 15)
    try:
        intraday_url = f"https://api.upstox.com/v3/historical-candle/intraday/{encoded_key}/{unit}/{interval}"
        if intraday_only and tf_u not in ("D", "1D"):
            urls = [intraday_url]
        else:
            urls = [f"https://api.upstox.com/v3/historical-candle/{encoded_key}/{unit}/{interval}/{to_date}/{from_date}"]
            if not is_closed:
                urls.append(intraday_url)
        for url in urls:
            try:
                res = _http_get_with_retry(session, url, headers=headers, timeout=12)
                if res.status_code == 200:
                    payload = res.json()
                    candles = payload.get("data", {}).get("candles", [])
                    for c in candles:
                        if len(c) >= 5:
                            rows.append((c[0], c[1], c[2], c[3], c[4], c[5] if len(c) > 5 else 0.0))
            except Exception:
                pass
    finally:
        if own_session:
            session.close()

    if not rows:
        return pd.DataFrame(columns=_OHLCV_COLS)

    df = pd.DataFrame(rows, columns=_OHLCV_COLS)
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    for col in ("open", "high", "low", "close", "volume"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["timestamp", "open", "high", "low", "close"])
    if df.empty:
        return pd.DataFrame(columns=_OHLCV_COLS)
    if df["timestamp"].dt.tz is None:
        df["timestamp"] = df["timestamp"].dt.tz_localize(IST)
    else:
        df["timestamp"] = df["timestamp"].dt.tz_convert(IST)
    out = df.sort_values("timestamp").drop_duplicates(subset=["timestamp"], keep="last").reset_index(drop=True)[_OHLCV_COLS]
    if tf_u in ("120", "240"):
        return resample_ohlcv(out, tf_u)
    return _filter_intraday_session(out, scan_tf)

def fetch_candles_definedge(broker_key, scan_tf, access_token, lookback_days=18, session=None):
    """Fetch OHLCV candles from Definedge SDS history endpoint with vectorized CSV parse."""
    if not access_token or not broker_key or "|" not in broker_key:
        return pd.DataFrame(columns=_OHLCV_COLS)

    exch, token_str = broker_key.split("|", 1)
    tf_u = str(scan_tf).upper().strip()
    sds_tf = "day" if tf_u in ("D", "1D") else "minute"
    now_ist = get_ist_now()

    chunk_days = 190 if sds_tf == "day" else 20
    windows = []
    cur_end = now_ist
    start_limit = now_ist - timedelta(days=int(lookback_days))
    while cur_end > start_limit:
        cur_start = max(start_limit, cur_end - timedelta(days=chunk_days))
        windows.append((cur_start, cur_end))
        cur_end = cur_start

    headers = {"Authorization": access_token}
    own_session = session is None
    if own_session:
        session = requests.Session()

    frames = []
    dt_fmt = "%d%m%Y" if sds_tf == "day" else "%d%m%Y%H%M"
    dt_len = 8 if sds_tf == "day" else 12
    try:
        for w_start, w_end in reversed(windows):
            from_str = w_start.strftime("%d%m%Y%H%M")
            to_str = w_end.strftime("%d%m%Y%H%M")
            url = f"https://data.definedgesecurities.com/sds/history/{exch}/{token_str}/{sds_tf}/{from_str}/{to_str}"
            try:
                res = _http_get_with_retry(session, url, headers=headers, timeout=12)
                if res.status_code != 200 or not res.text or not res.text.strip():
                    continue
                chunk_df = pd.read_csv(io.StringIO(res.text.strip()), header=None, skip_blank_lines=True)
                if chunk_df.shape[1] < 5:
                    continue
                raw_ts = chunk_df.iloc[:, 0].astype(str).str.strip().str.slice(0, dt_len)
                parsed_ts = pd.to_datetime(raw_ts, format=dt_fmt, errors="coerce")
                part = pd.DataFrame({
                    "timestamp": parsed_ts,
                    "open": pd.to_numeric(chunk_df.iloc[:, 1], errors="coerce"),
                    "high": pd.to_numeric(chunk_df.iloc[:, 2], errors="coerce"),
                    "low": pd.to_numeric(chunk_df.iloc[:, 3], errors="coerce"),
                    "close": pd.to_numeric(chunk_df.iloc[:, 4], errors="coerce"),
                    "volume": pd.to_numeric(chunk_df.iloc[:, 5], errors="coerce").fillna(0.0) if chunk_df.shape[1] > 5 else 0.0,
                }).dropna(subset=["timestamp", "open", "high", "low", "close"])
                if not part.empty:
                    part["timestamp"] = part["timestamp"].dt.tz_localize(IST)
                    frames.append(part)
            except Exception:
                pass
    finally:
        if own_session:
            session.close()

    if not frames:
        return pd.DataFrame(columns=_OHLCV_COLS)

    raw_df = pd.concat(frames, ignore_index=True)
    return resample_ohlcv(raw_df, "D" if sds_tf == "day" else scan_tf)

def fetch_candles_aliceblue(broker_key, scan_tf, user_session, lookback_days=18, session=None):
    """Fetch OHLCV candles from AliceBlue ChartAPIService/chart/history."""
    if not user_session or not broker_key or "|" not in broker_key:
        return pd.DataFrame(columns=_OHLCV_COLS)

    exch, token_str = broker_key.split("|", 1)
    tf_u = str(scan_tf).upper().strip()
    now_ist = get_ist_now()
    from_ist = now_ist - timedelta(days=int(lookback_days))
    res_map = {
        "1": "1", "2": "1", "3": "3", "5": "5", "10": "5",
        "15": "15", "30": "30", "60": "60", "120": "60", "240": "60",
        "D": "D", "1D": "D",
    }
    resolution = res_map.get(tf_u, "15")

    url = f"{ALICEBLUE_BASE_URL}/open-api/od/ChartAPIService/chart/history"
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {user_session}",
    }
    payload = {
        "token": token_str,
        "exchange": exch,
        "from": str(int(from_ist.timestamp() * 1000)),
        "to": str(int(now_ist.timestamp() * 1000)),
        "resolution": resolution,
    }

    own_session = session is None
    if own_session:
        session = requests.Session()

    rows = []
    try:
        res = session.post(url, headers=headers, json=payload, timeout=12)
        if res.status_code == 200:
            data = res.json()
            items = data.get("result") or data.get("data") or []
            for item in items:
                if not isinstance(item, dict):
                    continue
                t_raw = item.get("time", item.get("t", item.get("timestamp")))
                if t_raw is None:
                    continue
                try:
                    t_num = float(t_raw)
                    dt_val = datetime.fromtimestamp(t_num / 1000.0 if t_num > 1e12 else t_num, tz=IST)
                    rows.append((
                        dt_val,
                        float(item.get("open", item.get("o", 0.0))),
                        float(item.get("high", item.get("h", 0.0))),
                        float(item.get("low", item.get("l", 0.0))),
                        float(item.get("close", item.get("c", 0.0))),
                        float(item.get("volume", item.get("v", 0.0)) or 0.0),
                    ))
                except Exception:
                    continue
    except Exception:
        pass
    finally:
        if own_session:
            session.close()

    if not rows:
        return pd.DataFrame(columns=_OHLCV_COLS)

    raw_df = pd.DataFrame(rows, columns=_OHLCV_COLS)
    out = raw_df.sort_values("timestamp").drop_duplicates(subset=["timestamp"], keep="last").reset_index(drop=True)
    if tf_u in ("2", "10", "120", "240"):
        return resample_ohlcv(out, tf_u)
    return _filter_intraday_session(out, scan_tf)

def fetch_candles_batch(instrument_keys, scan_tf, access_token, provider="Definedge", key_map=None, progress_cb=None):
    """Fetch OHLCV candles concurrently with Q-Trend delta refresh + shared Q-Trend/JSTT disk cache."""
    unique_keys = [k for k in dict.fromkeys(instrument_keys) if k]
    if not unique_keys:
        return {}

    lookback_days = _hover_lookback_days(scan_tf)
    results = {}
    to_fetch = []
    delta_hist = {}

    for k in unique_keys:
        allow_stale = not bool(access_token)
        cached_df, status = _load_disk_candle_status(provider, scan_tf, k, min_lookback_days=lookback_days, allow_stale=allow_stale)
        if status == "fresh" and cached_df is not None:
            if not cached_df.empty:
                results[k] = cached_df
        elif access_token:
            if status == "delta" and cached_df is not None and not cached_df.empty:
                delta_hist[k] = cached_df
            to_fetch.append(k)

    if progress_cb and not to_fetch:
        progress_cb(len(unique_keys), len(unique_keys))
        return results

    if not to_fetch or not access_token:
        return results

    max_workers = 12 if provider == "Upstox" else 20
    session = requests.Session()
    adapter = HTTPAdapter(pool_connections=max_workers + 4, pool_maxsize=max_workers + 4)
    session.mount("https://", adapter)

    def _merge_delta(hist_df, new_df):
        if hist_df is None or hist_df.empty:
            return new_df
        if new_df is None or new_df.empty:
            return hist_df
        comb = pd.concat([hist_df, new_df], ignore_index=True)
        ts = pd.to_datetime(comb["timestamp"])
        if ts.dt.tz is None:
            ts = ts.dt.tz_localize(IST)
        else:
            ts = ts.dt.tz_convert(IST)
        comb["timestamp"] = ts
        return comb.sort_values("timestamp").drop_duplicates(subset=["timestamp"], keep="last").reset_index(drop=True)[_OHLCV_COLS]

    def _fetch_one(orig_k):
        hist_df = delta_hist.get(orig_k)
        is_delta = hist_df is not None
        lb = 2 if is_delta else lookback_days
        if provider == "Upstox":
            df_c = fetch_candles_upstox(orig_k, scan_tf, access_token, lookback_days=lb, session=session, intraday_only=is_delta)
        elif provider == "AliceBlue":
            bk = _normalize_broker_token_key(orig_k, key_map=key_map)
            df_c = fetch_candles_aliceblue(bk, scan_tf, access_token, lookback_days=lb, session=session)
        else:
            bk = _normalize_broker_token_key(orig_k, key_map=key_map)
            df_c = fetch_candles_definedge(bk, scan_tf, access_token, lookback_days=lb, session=session)
        merged = _merge_delta(hist_df, df_c)
        if merged is not None and not merged.empty:
            _save_disk_candle(provider, scan_tf, orig_k, merged)
            return orig_k, merged
        stale_df, _ = _load_disk_candle_status(provider, scan_tf, orig_k, min_lookback_days=lookback_days, allow_stale=True)
        return orig_k, stale_df

    done_cnt = len(results)
    total_cnt = len(unique_keys)
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futs = [executor.submit(_fetch_one, k) for k in to_fetch]
            for fut in concurrent.futures.as_completed(futs):
                done_cnt += 1
                try:
                    ok_k, ok_df = fut.result()
                    if ok_df is not None and not ok_df.empty:
                        results[ok_k] = ok_df
                except Exception:
                    pass
                if progress_cb:
                    progress_cb(done_cnt, total_cnt)
    finally:
        session.close()

    return results

def build_prev_levels_chart_payload(
    df_c,
    sym_label,
    ltp_val=0.0,
    pct_val=0.0,
    ref_h=0.0,
    ref_m=0.0,
    ref_c=0.0,
    ref_l=0.0,
    prev_close=0.0,
    tf_label="15",
    max_bars=200,
):
    """Build Previous Levels (1W PH/PM/PC/PL) hover chart payload matching TradingView sample."""
    if df_c is None or df_c.empty:
        return None

    work = df_c.copy()
    ts = pd.to_datetime(work["timestamp"])
    if ts.dt.tz is None:
        ts = ts.dt.tz_localize(IST)
    else:
        ts = ts.dt.tz_convert(IST)
    work["timestamp"] = ts
    work = work.sort_values("timestamp").drop_duplicates(subset=["timestamp"], keep="last").reset_index(drop=True)
    if str(tf_label).upper().strip() not in ("D", "1D"):
        work = _filter_intraday_session(work, tf_label)
        if work.empty:
            return None

    now_ist = get_ist_now()
    # Patch latest candle during active IST trading hours with live LTP
    try:
        live_ltp = float(ltp_val or 0.0)
    except (TypeError, ValueError):
        live_ltp = 0.0
    if live_ltp > 0:
        last_ts = work["timestamp"].iloc[-1]
        if last_ts.date() == now_ist.date() and (9, 15) <= (now_ist.hour, now_ist.minute) <= (15, 35):
            idx_last = work.index[-1]
            work.at[idx_last, "close"] = live_ltp
            work.at[idx_last, "high"] = max(float(work.at[idx_last, "high"]), live_ltp)
            work.at[idx_last, "low"] = min(float(work.at[idx_last, "low"]), live_ltp)

    # Identify previous completed ISO week from full OHLC series (using current IST week as anchor
    # so illiquid contracts whose last bar was last week still resolve their exact 1W OHLC)
    iso = work["timestamp"].dt.isocalendar()
    yw_pairs = list(zip(iso["year"].astype(int), iso["week"].astype(int)))
    now_iso = now_ist.isocalendar()
    anchor_yw = max((int(now_iso.year), int(now_iso.week)), yw_pairs[-1])
    prev_yws = sorted({yw for yw in yw_pairs if yw < anchor_yw})
    prev_yw = prev_yws[-1] if prev_yws else None

    cand_ph = 0.0
    cand_pl = 0.0
    cand_pc = 0.0
    h_ts = None
    l_ts = None
    pm_ts = None
    c_ts = None

    if prev_yw is not None:
        prev_pos = [i for i, yw in enumerate(yw_pairs) if yw == prev_yw]
        if prev_pos:
            sub = work.iloc[prev_pos]
            cand_ph = float(sub["high"].max())
            cand_pl = float(sub["low"].min())
            cand_pc = float(sub["close"].iloc[-1])
            pm_ts = sub["timestamp"].iloc[0]
            c_ts = sub["timestamp"].iloc[-1]
            h_ts = sub["timestamp"].loc[int(sub["high"].idxmax())]
            l_ts = sub["timestamp"].loc[int(sub["low"].idxmin())]

    # Trim display window (200 bars on 15m = ~8 full trading days: full Previous Week + Current Week)
    max_bars = max(35, min(260, int(max_bars or 200)))
    if len(work) > max_bars:
        work = work.iloc[-max_bars:].reset_index(drop=True)

    # Map level start timestamps onto trimmed display window (clamp to 0 if bar precedes window)
    ts_list = work["timestamp"].tolist()
    def _ts_to_idx(target_ts):
        if target_ts is None or not ts_list:
            return 0
        for idx_i, tv in enumerate(ts_list):
            if tv >= target_ts:
                return idx_i
        return len(ts_list) - 1

    h_idx = _ts_to_idx(h_ts)
    pm_idx = _ts_to_idx(pm_ts)
    c_idx = _ts_to_idx(c_ts)
    l_idx = _ts_to_idx(l_ts)

    # Use actual 1W OHLC levels from candles (exact TradingView 'Previous Levels 1W' behavior)
    # Only fall back to valid (> 0) table values if previous week had no bars in candle history
    if cand_ph > 0 and cand_pl > 0:
        ph_val = round(cand_ph, 2)
        pl_val = round(cand_pl, 2)
        pc_val = round(cand_pc, 2)
        pm_val = round((cand_ph + cand_pl) / 2.0, 2)
    else:
        ph_val = round(float(ref_h), 2) if (ref_h and float(ref_h) > 0) else 0.0
        pl_val = round(float(ref_l), 2) if (ref_l and float(ref_l) > 0) else 0.0
        pc_val = round(float(ref_c), 2) if (ref_c and float(ref_c) > 0) else 0.0
        pm_val = round((ph_val + pl_val) / 2.0, 2) if (ph_val > 0 and pl_val > 0) else 0.0

    bars = []
    prev_day_key = None
    for row in work.itertuples(index=False):
        t_val = row.timestamp
        d_key = (t_val.year, t_val.month, t_val.day)
        day_lbl = str(t_val.day) if (prev_day_key is None or d_key != prev_day_key) else ""
        prev_day_key = d_key
        bars.append([
            t_val.strftime("%H:%M") if str(tf_label).upper() not in ("D", "1D") else t_val.strftime("%d %b"),
            day_lbl,
            round(float(row.open), 2),
            round(float(row.high), 2),
            round(float(row.low), 2),
            round(float(row.close), 2),
        ])

    disp_ltp = round(live_ltp if live_ltp > 0 else float(work["close"].iloc[-1]), 2)
    tf_s = "1D" if str(tf_label).upper() in ("D", "1D") else f"{tf_label}m"
    return {
        "sym": str(sym_label),
        "tf": str(tf_label),
        "tf_s": tf_s,
        "ltp": disp_ltp,
        "pct": round(float(pct_val or 0.0), 2),
        "pc_day": round(float(prev_close or 0.0), 2),
        "ph": ph_val,
        "pm": pm_val,
        "pc": pc_val,
        "pl": pl_val,
        "h_idx": int(h_idx),
        "pm_idx": int(pm_idx),
        "c_idx": int(c_idx),
        "l_idx": int(l_idx),
        "bars": bars,
    }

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
    "chk_tp": False,
    "chk_broker": False,
    "fo_chk_tv": True,
    "fo_chk_tp": False,
    "fo_chk_broker": False,
    "eq_chk_tv": True,
    "eq_chk_tp": False,
    "eq_chk_broker": False,
    "he_chk_tv": False,
    "he_chk_tp": False,
    "he_chk_broker": False,
    "hc_enabled": True,
    "hc_tf": "15",
    "hc_bars": 200,
    "hc_width": 720,
}

def _build_hc_theme_colors(is_dark):
    """Return shared light/dark SVG palette for Previous Levels (1W PH/PM/PC/PL) hover charts."""
    return {
        "bg": "#0f172a" if is_dark else "#ffffff",
        "hdr_bg": "#1e293b" if is_dark else "#f8fafc",
        "border": "#334155" if is_dark else "#cbd5e1",
        "muted": "#94a3b8" if is_dark else "#475569",
        "txt": "#e2e8f0" if is_dark else "#0f172a",
        "grid": "rgba(148,163,184,0.12)" if is_dark else "rgba(15,23,42,0.065)",
        "sess": "rgba(96,165,250,0.42)" if is_dark else "rgba(37,99,235,0.42)",
        "bull_fill": "#0f172a" if is_dark else "#ffffff",
        "bull_stroke": "#cbd5e1" if is_dark else "#1e293b",
        "bear_fill": "#94a3b8" if is_dark else "#334155",
        "pc_col": "#e2e8f0" if is_dark else "#0f0f0f",
        "pc_bg": "rgba(226,232,240,0.18)" if is_dark else "rgba(15,23,42,0.12)",
        "ltp_bg": "#e2e8f0" if is_dark else "#0f172a",
        "ltp_txt": "#0f172a" if is_dark else "#ffffff",
        "hl_bg": "#1e293b" if is_dark else "#e2e8f0",
        "hl_txt": "#cbd5e1" if is_dark else "#1e293b",
        "ph_col": "#60a5fa" if is_dark else "#2563eb",
        "ph_bg": "rgba(96,165,250,0.18)" if is_dark else "rgba(91,156,246,0.18)",
        "ph_line": "#5b9cf6",
        "pm_col": "#cbd5e1" if is_dark else "#475569",
        "pm_bg": "rgba(148,163,184,0.18)" if is_dark else "rgba(120,123,134,0.16)",
        "pm_line": "#787b86",
        "pl_col": "#e9d5ff" if is_dark else "#9333ea",
        "pl_bg": "rgba(192,132,252,0.18)" if is_dark else "rgba(186,104,200,0.18)",
        "pl_line": "#ba68c8",
    }

def _prev_levels_svg_js(hc_cfg):
    """Return shared JS SVG builder helpers (single and triple HawkEye Previous Levels panels)."""
    return f"""
  const HC_THEME = {json.dumps(hc_cfg)};
  function fmtNum(v) {{
    if (v === null || v === undefined || isNaN(v)) return "";
    return Number(v).toLocaleString("en-IN", {{ minimumFractionDigits: 1, maximumFractionDigits: 2 }});
  }}
  function resolvePills(pills, yMinPx, yMaxPx, minGap) {{
    const sorted = pills.slice().sort(function(a, b) {{ return a.rawY - b.rawY; }});
    for (let i = 0; i < sorted.length; i++) {{
      sorted[i].y = Math.max(yMinPx, Math.min(yMaxPx, sorted[i].rawY));
      if (i > 0 && sorted[i].y - sorted[i - 1].y < minGap) {{
        sorted[i].y = sorted[i - 1].y + minGap;
      }}
    }}
    if (sorted.length && sorted[sorted.length - 1].y > yMaxPx) {{
      sorted[sorted.length - 1].y = yMaxPx;
      for (let i = sorted.length - 2; i >= 0; i--) {{
        if (sorted[i + 1].y - sorted[i].y < minGap) {{
          sorted[i].y = sorted[i + 1].y - minGap;
        }}
      }}
    }}
    return sorted;
  }}
  function renderPrevLevelsSvg(data, W, priceH, accentBg, emptyLabel) {{
    const hdrH = 40;
    const xH = 19;
    const H = hdrH + priceH + xH;
    if (!data || !data.bars || !data.bars.length) {{
      return '<div class="he-empty" style="width:' + W + 'px;height:' + H + 'px;background:' + HC_THEME.bg + ';">' +
        '<div><div style="font-weight:800;margin-bottom:4px;color:' + HC_THEME.txt + ';">' + escXml(emptyLabel || "No Data") + '</div>No candles loaded</div></div>';
    }}
    const bars = data.bars;
    const n = bars.length;
    const compact = W < 360;
    const padL = 5, rw = compact ? 76 : 90;
    const plotW = W - padL - rw - 2;
    const axX = padL + plotW;
    const pyTop = hdrH + 6;
    const pyBot = hdrH + priceH - 6;

    let minL = Infinity, maxH = -Infinity;
    for (let i = 0; i < n; i++) {{
      if (bars[i][3] > maxH) maxH = bars[i][3];
      if (bars[i][4] < minL) minL = bars[i][4];
    }}
    if (!isFinite(minL) || !isFinite(maxH)) return "";
    const cHigh = maxH, cLow = minL;
    [data.ph, data.pm, data.pc, data.pl, data.ltp].forEach(function(lv) {{
      if (lv > 0 && lv <= cHigh * 8 && lv >= cLow * 0.12) {{
        if (lv > maxH) maxH = lv;
        if (lv < minL) minL = lv;
      }}
    }});
    if (maxH <= minL) maxH = minL + 1;
    const padY = (maxH - minL) * 0.065;
    const yMin = minL - padY;
    const yMax = maxH + padY;
    function py(v) {{
      return pyTop + ((yMax - v) / (yMax - yMin)) * (pyBot - pyTop);
    }}
    const step = plotW / n;
    function bx(idx) {{
      return padL + (idx + 0.5) * step;
    }}
    const cw = Math.max(1.5, Math.min(8, step * 0.68));

    const svgParts = [];
    svgParts.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="' + HC_THEME.bg + '"/>');
    if (accentBg) {{
      svgParts.push('<rect x="0" y="0" width="' + W + '" height="' + hdrH + '" fill="' + accentBg + '"/>');
    }}

    const last = bars[n - 1];
    const pctVal = Number(data.pct || 0);
    const pctStr = (pctVal >= 0 ? "+" : "") + pctVal.toFixed(2) + "%";
    const pctCol = pctVal >= 0 ? "#10b981" : "#ef4444";
    const ohlcTxt = compact ? "" : (' O' + fmtNum(last[2]) + ' H' + fmtNum(last[3]) + ' L' + fmtNum(last[4]) + ' C' + fmtNum(last[5]));
    svgParts.push(
      '<text x="7" y="15" font-size="' + (compact ? "10" : "11") + '" font-weight="700" fill="' + HC_THEME.txt + '">' +
      escXml(data.sym) + ' · ' + escXml(data.tf_s || "15m") + (compact ? "" : " · NSE") +
      (ohlcTxt ? '<tspan font-weight="500" font-size="9.4" fill="' + HC_THEME.muted + '">' + ohlcTxt + '</tspan>' : "") +
      '<tspan font-weight="700" font-size="' + (compact ? "9.5" : "10") + '" fill="' + pctCol + '">  ' + escXml(pctStr) + '</tspan></text>'
    );
    svgParts.push(
      '<text x="7" y="31" font-size="' + (compact ? "8.6" : "9.5") + '" font-weight="600" fill="' + HC_THEME.muted + '">' +
      (compact ? "1W " : "Previous Levels (1W)  ") +
      '<tspan fill="' + HC_THEME.ph_col + '" font-weight="700">PH ' + escXml(fmtNum(data.ph)) + '</tspan>  ' +
      '<tspan fill="' + HC_THEME.pm_col + '" font-weight="700">PM ' + escXml(fmtNum(data.pm)) + '</tspan>  ' +
      '<tspan fill="' + HC_THEME.pc_col + '" font-weight="700">PC ' + escXml(fmtNum(data.pc)) + '</tspan>  ' +
      '<tspan fill="' + HC_THEME.pl_col + '" font-weight="700">PL ' + escXml(fmtNum(data.pl)) + '</tspan></text>'
    );
    svgParts.push('<line x1="0" y1="' + hdrH + '" x2="' + W + '" y2="' + hdrH + '" stroke="' + HC_THEME.grid + '" stroke-width="1"/>');

    const gridSteps = 5;
    const axisTicks = [];
    for (let g = 0; g <= gridSteps; g++) {{
      const val = yMin + ((yMax - yMin) * (g + 0.5)) / (gridSteps + 1);
      const yy = py(val);
      if (yy < pyTop + 2 || yy > pyBot - 2) continue;
      svgParts.push('<line x1="' + padL + '" y1="' + yy.toFixed(1) + '" x2="' + axX + '" y2="' + yy.toFixed(1) + '" stroke="' + HC_THEME.grid + '" stroke-width="1"/>');
      axisTicks.push({{ yy: yy, txt: fmtNum(val) }});
    }}

    const xBase = H - xH;
    const dayXs = [];
    let lastDayX = -999;
    for (let i = 0; i < n; i++) {{
      if (bars[i][1]) {{
        const x = bx(i);
        dayXs.push(x);
        if (i > 0) {{
          svgParts.push('<line x1="' + x.toFixed(1) + '" y1="' + hdrH + '" x2="' + x.toFixed(1) + '" y2="' + xBase + '" stroke="' + HC_THEME.sess + '" stroke-width="1" stroke-dasharray="1.5 2.5"/>');
        }}
        if (x - lastDayX >= 18) {{
          svgParts.push('<text x="' + x.toFixed(1) + '" y="' + (xBase + 13) + '" font-size="9" font-weight="800" text-anchor="middle" fill="' + HC_THEME.txt + '">' + escXml(bars[i][1]) + '</text>');
          lastDayX = x;
        }}
      }}
    }}
    let lastTickX = -999;
    for (let i = 0; i < n; i++) {{
      if (bars[i][1]) continue;
      const x = bx(i);
      if (x - lastTickX < 58 || axX - x < 22) continue;
      let tooClose = false;
      for (let d = 0; d < dayXs.length; d++) {{ if (Math.abs(x - dayXs[d]) < 28) {{ tooClose = true; break; }} }}
      if (tooClose) continue;
      svgParts.push('<text x="' + x.toFixed(1) + '" y="' + (xBase + 13) + '" font-size="8.4" text-anchor="middle" fill="' + HC_THEME.muted + '">' + escXml(bars[i][0]) + '</text>');
      lastTickX = x;
    }}

    const yHi = py(cHigh), yLo = py(cLow);
    svgParts.push('<line x1="' + padL + '" y1="' + yHi.toFixed(1) + '" x2="' + axX + '" y2="' + yHi.toFixed(1) + '" stroke="' + HC_THEME.muted + '" stroke-width="0.9" stroke-dasharray="1.5 2.5" opacity="0.5"/>');
    svgParts.push('<line x1="' + padL + '" y1="' + yLo.toFixed(1) + '" x2="' + axX + '" y2="' + yLo.toFixed(1) + '" stroke="' + HC_THEME.muted + '" stroke-width="0.9" stroke-dasharray="1.5 2.5" opacity="0.5"/>');

    if (data.pc_day > 0 && data.pc_day >= yMin && data.pc_day <= yMax) {{
      const yPcDay = py(data.pc_day);
      svgParts.push('<line x1="' + padL + '" y1="' + yPcDay.toFixed(1) + '" x2="' + axX + '" y2="' + yPcDay.toFixed(1) + '" stroke="' + HC_THEME.muted + '" stroke-width="0.9" stroke-dasharray="1.5 2.5" opacity="0.45"/>');
    }}

    for (let i = 0; i < n; i++) {{
      const b = bars[i], o = b[2], h = b[3], l = b[4], c = b[5];
      const x = bx(i);
      const isBull = c >= o;
      const yo = py(o), yc = py(c), yh = py(h), yl = py(l);
      const bTop = Math.min(yo, yc), bH = Math.max(1.2, Math.abs(yo - yc));
      const wickC = isBull ? HC_THEME.bull_stroke : HC_THEME.bear_fill;
      svgParts.push('<line x1="' + x.toFixed(1) + '" y1="' + yh.toFixed(1) + '" x2="' + x.toFixed(1) + '" y2="' + yl.toFixed(1) + '" stroke="' + wickC + '" stroke-width="0.95"/>');
      if (isBull) {{
        svgParts.push('<rect x="' + (x - cw / 2).toFixed(1) + '" y="' + bTop.toFixed(1) + '" width="' + cw.toFixed(1) + '" height="' + bH.toFixed(1) + '" fill="' + HC_THEME.bull_fill + '" stroke="' + HC_THEME.bull_stroke + '" stroke-width="0.9"/>');
      }} else {{
        svgParts.push('<rect x="' + (x - cw / 2).toFixed(1) + '" y="' + bTop.toFixed(1) + '" width="' + cw.toFixed(1) + '" height="' + bH.toFixed(1) + '" fill="' + HC_THEME.bear_fill + '" stroke="' + HC_THEME.bear_fill + '" stroke-width="0.5"/>');
      }}
    }}

    const pills = [];
    pills.push({{ rawY: yHi, label: "High " + fmtNum(cHigh), bg: HC_THEME.hl_bg, fg: HC_THEME.hl_txt }});
    pills.push({{ rawY: yLo, label: "Low " + fmtNum(cLow), bg: HC_THEME.hl_bg, fg: HC_THEME.hl_txt }});

    const lvlDefs = [
      {{ val: data.ph, idx: data.h_idx, tag: "1W PH", line: HC_THEME.ph_line, bg: HC_THEME.ph_bg, fg: HC_THEME.ph_col }},
      {{ val: data.pm, idx: data.pm_idx, tag: "1W PM", line: HC_THEME.pm_line, bg: HC_THEME.pm_bg, fg: HC_THEME.pm_col }},
      {{ val: data.pc, idx: data.c_idx, tag: "1W PC", line: HC_THEME.pc_col, bg: HC_THEME.pc_bg, fg: HC_THEME.pc_col }},
      {{ val: data.pl, idx: data.l_idx, tag: "1W PL", line: HC_THEME.pl_line, bg: HC_THEME.pl_bg, fg: HC_THEME.pl_col }},
    ];
    lvlDefs.forEach(function(lv) {{
      if (lv.val > 0 && lv.val >= yMin && lv.val <= yMax) {{
        const yy = py(lv.val);
        const startI = Math.max(0, Math.min(n - 1, lv.idx || 0));
        const x1 = bx(startI);
        svgParts.push('<line x1="' + x1.toFixed(1) + '" y1="' + yy.toFixed(1) + '" x2="' + axX + '" y2="' + yy.toFixed(1) + '" stroke="' + lv.line + '" stroke-width="1.25" stroke-dasharray="4 3"/>');
        pills.push({{ rawY: yy, label: lv.tag + " " + fmtNum(lv.val), bg: lv.bg, fg: lv.fg }});
      }}
    }});

    const ltpVal = (data.ltp > 0) ? data.ltp : last[5];
    if (ltpVal > 0) {{
      const yLtp = Math.max(pyTop + 4, Math.min(pyBot - 4, py(ltpVal)));
      svgParts.push('<line x1="' + padL + '" y1="' + yLtp.toFixed(1) + '" x2="' + axX + '" y2="' + yLtp.toFixed(1) + '" stroke="' + HC_THEME.ltp_bg + '" stroke-width="0.9" stroke-dasharray="1.5 2"/>');
      pills.push({{ rawY: yLtp, label: fmtNum(ltpVal), bg: HC_THEME.ltp_bg, fg: HC_THEME.ltp_txt }});
    }}

    svgParts.push('<line x1="' + axX + '" y1="' + hdrH + '" x2="' + axX + '" y2="' + xBase + '" stroke="' + HC_THEME.grid + '" stroke-width="1"/>');
    svgParts.push('<line x1="0" y1="' + xBase + '" x2="' + W + '" y2="' + xBase + '" stroke="' + HC_THEME.grid + '" stroke-width="1"/>');

    const resolved = resolvePills(pills, pyTop + 7, pyBot - 7, 14.5);
    axisTicks.forEach(function(tk) {{
      const occluded = resolved.some(function(p) {{ return Math.abs(p.y - tk.yy) < 12; }});
      if (!occluded) {{
        svgParts.push('<text x="' + (axX + 4) + '" y="' + (tk.yy + 3).toFixed(1) + '" font-size="' + (compact ? "8.2" : "9") + '" fill="' + HC_THEME.muted + '">' + escXml(tk.txt) + '</text>');
      }}
    }});
    resolved.forEach(function(p) {{
      const pw = Math.min(rw - 4, Math.max(44, p.label.length * (compact ? 4.8 : 5.2) + 9));
      const pyTopRect = p.y - 6.5;
      svgParts.push('<rect x="' + (axX + 2) + '" y="' + pyTopRect.toFixed(1) + '" width="' + pw.toFixed(1) + '" height="13" rx="2.5" fill="' + p.bg + '"/>');
      svgParts.push('<text x="' + (axX + 2 + pw / 2).toFixed(1) + '" y="' + (p.y + 3).toFixed(1) + '" text-anchor="middle" font-size="' + (compact ? "7.8" : "8.6") + '" font-weight="700" fill="' + p.fg + '">' + escXml(p.label) + '</text>');
    }});

    return '<svg xmlns="http://www.w3.org/2000/svg" width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" style="display:block;font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;">' + svgParts.join("") + '</svg>';
  }}
"""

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

def _render_side_section(title_html, opt_type, count_cls, df_side, display_cols, color_hcl_fn, color_p_fn, color_m_fn, format_dict, theme, charts_map=None, chart_width=720):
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
    _render_option_table(df_side, display_cols, color_hcl_fn, color_p_fn, color_m_fn, format_dict, theme, charts_map=charts_map, chart_width=chart_width)

def _chart_row_key(row_dict):
    """Build a stable lookup key for matching table rows to hover chart payloads."""
    ik = str(row_dict.get("instrument_key") or "").strip()
    if ik:
        return ik
    sym = str(row_dict.get("Symbol") or "").strip()
    ot = str(row_dict.get("OptionType") or "").strip()
    sp = str(row_dict.get("StrikePrice") or "").strip()
    return f"{sym}_{ot}_{sp}"

def _render_option_table(df_side, display_cols, color_hcl_fn, color_p_fn, color_m_fn, format_dict, theme, charts_map=None, chart_width=720):
    """Render a styled HTML table with TradingView right-click menu and Previous Levels SVG hover chart."""
    if df_side.empty:
        st.info("No matching rows for the current filters.")
        return

    charts_map = charts_map or {}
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
    full_records = df_side.to_dict("records")
    sr_indices = disp.index.tolist()
    body_rows = []
    active_charts = {}
    for row_i, (sr_idx, row_vals, full_vals) in enumerate(zip(sr_indices, records, full_records)):
        ck = _chart_row_key(full_vals)
        has_chart = ck in charts_map
        if has_chart:
            active_charts[ck] = charts_map[ck]
        tds = [f'<td class="td-sr" data-val="{sr_idx}">{sr_idx}</td>']
        for col in cols:
            raw_v = row_vals[col]
            txt = _esc(_fmt_cell(col, raw_v))
            sv = _esc(_sort_val(col, raw_v))
            st_css = style_cols[col][row_i]
            style_attr = f' style="{_esc(st_css)}"' if st_css else ""
            if col == "Symbol":
                if has_chart:
                    tds.append(
                        f'<td class="td-sym has-chart" data-val="{sv}" data-ck="{_esc(ck)}"{style_attr}>'
                        f'<span class="sym-hover">{txt}</span></td>'
                    )
                else:
                    tds.append(f'<td class="td-sym" data-val="{sv}"{style_attr}>{txt}</td>')
            elif col == "Tradingview Scrip":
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
    min_h_for_chart = min(560, max(445, int(chart_width * 0.50) + 80)) if active_charts else 280
    tbl_max_h = min(1150, max(min_h_for_chart, 44 + len(disp) * 35))
    iframe_h = tbl_max_h + 10
    charts_json = json.dumps(active_charts, separators=(",", ":")).replace("<", "\\u003c")
    hc_cfg = _build_hc_theme_colors(is_dark)
    hc_bg = hc_cfg["bg"]
    hc_border = hc_cfg["border"]
    hc_txt = hc_cfg["txt"]
    svg_js_lib = _prev_levels_svg_js(hc_cfg)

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
  table.of-tbl tbody td.td-sym.has-chart {{ cursor: pointer; }}
  table.of-tbl tbody td.td-sym.has-chart .sym-hover {{
    border-bottom: 1px dashed {"rgba(148,163,184,0.55)" if is_dark else "rgba(37,99,235,0.48)"};
    padding-bottom: 1px;
  }}
  table.of-tbl tbody td.td-tv {{ cursor: context-menu; }}
  th.sort-asc::after {{ content: " ▲"; font-size: 10px; opacity: 0.7; }}
  th.sort-desc::after {{ content: " ▼"; font-size: 10px; opacity: 0.7; }}
  #hc-tip {{
    position: fixed;
    display: none;
    z-index: 9999;
    width: auto;
    background: {hc_bg};
    color: {hc_txt};
    border: 1px solid {hc_border};
    border-radius: 8px;
    box-shadow: {"0 20px 50px rgba(0,0,0,0.68)" if is_dark else "0 16px 40px rgba(15,23,42,0.22)"};
    overflow: hidden;
    pointer-events: none;
    padding: 0;
  }}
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
<div id="hc-tip"></div>
<div id="tv-ctx-menu"></div>
<div id="copy-toast"></div>
<script>
(function() {{
  const CHARTS = {charts_json};
  const tbl = document.getElementById("oftbl");
  const tbody = tbl.querySelector("tbody");
  const toast = document.getElementById("copy-toast");
  const ctxMenu = document.getElementById("tv-ctx-menu");
  const tip = document.getElementById("hc-tip");
  let anchorPos = null, focusPos = null, isDragging = false, toastTimer = null, hideTimer = null, activeCk = null;

{svg_js_lib}
  function renderChart(data) {{
    if (!tip || !data || !data.bars || !data.bars.length) return;
    const W = Math.min({int(chart_width)}, Math.max(260, window.innerWidth - 16));
    const targetPriceH = Math.max(240, Math.min(460, Math.round(W * 0.52)));
    const priceH = Math.min(targetPriceH, Math.max(220, window.innerHeight - 59 - 18));
    tip.innerHTML = renderPrevLevelsSvg(data, W, priceH, null, data.sym);
  }}
  function moveTip(e) {{
    if (!tip || tip.style.display === "none") return;
    const tw = tip.offsetWidth || 600;
    const th = tip.offsetHeight || 390;
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    let left = e.clientX + 18;
    if (left + tw > vw - 8) left = e.clientX - tw - 14;
    if (left < 6) left = Math.max(4, Math.min(vw - tw - 4, Math.floor((vw - tw) / 2)));
    let top = e.clientY - Math.floor(th * 0.35);
    if (top + th > vh - 6) top = vh - th - 6;
    if (top < 6) top = 6;
    tip.style.left = Math.round(left) + "px";
    tip.style.top = Math.round(top) + "px";
  }}
  function showTipForCell(td, e) {{
    const ck = td.getAttribute("data-ck");
    if (!ck || !CHARTS[ck] || !tip) return;
    if (hideTimer) {{ clearTimeout(hideTimer); hideTimer = null; }}
    if (activeCk !== ck) {{
      activeCk = ck;
      renderChart(CHARTS[ck]);
    }}
    tip.style.display = "block";
    moveTip(e);
  }}
  function scheduleHideTip() {{
    if (hideTimer) clearTimeout(hideTimer);
    hideTimer = setTimeout(function() {{
      if (tip) tip.style.display = "none";
      activeCk = null;
    }}, 80);
  }}
  tbody.addEventListener("mouseover", function(e) {{
    const td = e.target.closest("td.td-sym.has-chart");
    if (!td) return;
    showTipForCell(td, e);
  }});
  tbody.addEventListener("mousemove", function(e) {{
    if (activeCk && tip && tip.style.display === "block") moveTip(e);
  }});
  tbody.addEventListener("mouseout", function(e) {{
    const td = e.target.closest("td.td-sym.has-chart");
    if (!td) return;
    if (e.relatedTarget && td.contains(e.relatedTarget)) return;
    scheduleHideTip();
  }});
  tbody.addEventListener("mouseleave", scheduleHideTip);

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
    is_he = (active_segment == "HawkEye")
    seg_p = "he" if is_he else ("eq" if is_spot else "fo")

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
                "chk_fo_tv", "chk_fo_tp", "chk_fo_broker",
                "chk_eq_tv", "chk_eq_tp", "chk_eq_broker",
                "chk_he_tv", "chk_he_tp", "chk_he_broker",
                "he_sort_select",
                "hc_enabled_check", "hc_tf_select", "hc_bars_slider", "hc_width_slider",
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
        if not is_he:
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
        else:
            layout_view = sf["layout"]
            inside_filter = sf["inside"]
            diff_mode = sf.get("diff_mode", "C - L")
            filter_metric = sf["filter_metric"]
            min_pct_input = sf["min_pct"]
            max_pct_input = sf["max_pct"]
            he_sort_opts = ["%P", "Symbol", "ltp"]
            cur_he_sort = sf["sort_by"] if sf["sort_by"] in he_sort_opts else "%P"
            sort_by = st.selectbox(
                "↕️ Sort By",
                options=he_sort_opts,
                index=he_sort_opts.index(cur_he_sort),
                format_func=lambda x: {"%P": "Spot %P", "Symbol": "Symbol (A-Z)", "ltp": "Spot LTP"}.get(x, x),
                help="Sort HawkEye comparison rows by Spot %P, Alphabetical Symbol, or Spot LTP.",
                key="he_sort_select",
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

        if not is_he:
            color_toggle = st.radio(
                "🎨 Shading",
                options=color_opts,
                index=color_opts.index(sf["color"]) if sf["color"] in color_opts else 0,
                horizontal=True,
                help="Toggle heatmap shading on %P, %H/%C/%M/%L, and gray highlight on M when LTP < M.",
                key="color_toggle_radio",
            )
        else:
            color_toggle = sf.get("color", "On")

        hc_enabled = st.checkbox(
            "🕯️ Hover Chart",
            value=bool(sf.get("hc_enabled", True)),
            help="Show TradingView-style Previous Levels (1W PH/PM/PC/PL) chart when hovering Symbol cells.",
            key="hc_enabled_check",
        )
        hc_tf_opts = ["1", "2", "3", "5", "10", "15", "30", "60", "120", "240", "D"]
        hc_tf_labels = {
            "1": "1m", "2": "2m", "3": "3m", "5": "5m", "10": "10m",
            "15": "15m", "30": "30m", "60": "1H (60m)", "120": "2H (120m)", "240": "4H (240m)", "D": "Daily (D)",
        }
        with st.expander("Hover Chart Settings", expanded=False):
            hc_tf = st.selectbox(
                "Timeframe",
                options=hc_tf_opts,
                index=hc_tf_opts.index(sf.get("hc_tf", "15")) if sf.get("hc_tf", "15") in hc_tf_opts else 5,
                format_func=lambda x: hc_tf_labels.get(x, x),
                help="Candle timeframe used for hover charts (1m to 4H intraday, or Daily).",
                key="hc_tf_select",
            )
            hc_bars = st.slider(
                "Candles Shown",
                min_value=25,
                max_value=250,
                value=max(25, min(250, int(sf.get("hc_bars", 200)))),
                step=5,
                key="hc_bars_slider",
            )
            hc_width = st.slider(
                "Chart Width (px)",
                min_value=220,
                max_value=1080,
                value=max(220, min(1080, int(sf.get("hc_width", 720)))),
                step=20,
                key="hc_width_slider",
            )

        st.caption("Scrip Columns", help="Independent per tab (Options / Spot / HawkEye).")
        _seg_def_tv = seg_p in ("fo", "eq")
        show_tv_scrip = st.checkbox(
            "TV",
            value=bool(sf.get(f"{seg_p}_chk_tv", _seg_def_tv)),
            help="Show Tradingview Scrip column.",
            key=f"chk_{seg_p}_tv",
        )
        show_tp_scrip = st.checkbox(
            "TP",
            value=bool(sf.get(f"{seg_p}_chk_tp", False)),
            help="Show Trade Point Scrip column.",
            key=f"chk_{seg_p}_tp",
        )
        show_broker_scrip = st.checkbox(
            "Broker",
            value=bool(sf.get(f"{seg_p}_chk_broker", False)),
            help="Show Broker Scrip column.",
            key=f"chk_{seg_p}_broker",
        )

        fo_chk_tv = show_tv_scrip if seg_p == "fo" else bool(sf.get("fo_chk_tv", True))
        fo_chk_tp = show_tp_scrip if seg_p == "fo" else bool(sf.get("fo_chk_tp", False))
        fo_chk_brk = show_broker_scrip if seg_p == "fo" else bool(sf.get("fo_chk_broker", False))
        eq_chk_tv = show_tv_scrip if seg_p == "eq" else bool(sf.get("eq_chk_tv", True))
        eq_chk_tp = show_tp_scrip if seg_p == "eq" else bool(sf.get("eq_chk_tp", False))
        eq_chk_brk = show_broker_scrip if seg_p == "eq" else bool(sf.get("eq_chk_broker", False))
        he_chk_tv = show_tv_scrip if seg_p == "he" else bool(sf.get("he_chk_tv", False))
        he_chk_tp = show_tp_scrip if seg_p == "he" else bool(sf.get("he_chk_tp", False))
        he_chk_brk = show_broker_scrip if seg_p == "he" else bool(sf.get("he_chk_broker", False))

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
            "fo_chk_tv": fo_chk_tv,
            "fo_chk_tp": fo_chk_tp,
            "fo_chk_broker": fo_chk_brk,
            "eq_chk_tv": eq_chk_tv,
            "eq_chk_tp": eq_chk_tp,
            "eq_chk_broker": eq_chk_brk,
            "he_chk_tv": he_chk_tv,
            "he_chk_tp": he_chk_tp,
            "he_chk_broker": he_chk_brk,
            "hc_enabled": hc_enabled,
            "hc_tf": hc_tf,
            "hc_bars": int(hc_bars),
            "hc_width": int(hc_width),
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

def _prepare_hover_charts_map(df_filtered, access_token, api_provider, sf, seg_tag="options", show_caption=True):
    """Load/fetch OHLCV candles for filtered rows and build Previous Levels hover chart payloads."""
    if not sf.get("hc_enabled", True) or df_filtered.empty:
        return {}

    hc_tf = str(sf.get("hc_tf", "15"))
    hc_bars = int(sf.get("hc_bars", 200))
    tf_disp = "1D" if hc_tf.upper() in ("D", "1D") else f"{hc_tf}m"

    sess_cache = st.session_state.setdefault("hover_candle_cache", {})
    key_map = None
    if "definedge_key" in df_filtered.columns:
        key_map = dict(zip(df_filtered["instrument_key"], df_filtered["definedge_key"]))

    unique_keys = [k for k in df_filtered["instrument_key"].dropna().unique().tolist() if k]
    if not unique_keys:
        return {}

    lookback_days = _hover_lookback_days(hc_tf)
    resample_sources = {
        "240": ("60", "30", "15", "5"),
        "120": ("60", "30", "15", "5"),
        "60": ("30", "15", "5"),
        "30": ("15", "5"),
        "15": ("5", "3", "1"),
        "10": ("5", "1"),
        "3": ("1",),
        "2": ("1",),
    }.get(hc_tf, ())
    missing_keys = []
    for k in unique_keys:
        ck = (api_provider, hc_tf, k)
        if ck in sess_cache and isinstance(sess_cache[ck], pd.DataFrame) and not sess_cache[ck].empty:
            continue
        disk_df, disk_status = _load_disk_candle_status(api_provider, hc_tf, k, min_lookback_days=lookback_days, allow_stale=not bool(access_token))
        if disk_status == "fresh":
            if disk_df is not None and not disk_df.empty:
                sess_cache[ck] = disk_df
            else:
                sess_cache[ck] = pd.DataFrame(columns=_OHLCV_COLS)
            continue
        # Zero-network RAM/disk resampling from lower TFs (e.g., 15m -> 30m/60m) matching Q-Trendfilter
        resampled = None
        for src_tf in resample_sources:
            src_ck = (api_provider, src_tf, k)
            src_df = sess_cache.get(src_ck)
            if src_df is None or not isinstance(src_df, pd.DataFrame) or src_df.empty:
                src_df = _load_disk_candle(api_provider, src_tf, k, min_lookback_days=lookback_days, allow_stale=not bool(access_token))
                if src_df is not None and not src_df.empty:
                    sess_cache[src_ck] = src_df
            if src_df is not None and not src_df.empty:
                cand = resample_ohlcv(src_df, hc_tf)
                if cand is not None and not cand.empty:
                    resampled = cand
                    break
        if resampled is not None:
            sess_cache[ck] = resampled
        elif access_token:
            missing_keys.append(k)

    # Auto-fetch up to 100 contracts/stocks in parallel; offer one-click load-all when more remain
    load_all_clicked = False
    if missing_keys and access_token:
        auto_batch = missing_keys[:100]
        extra_missing = len(missing_keys) - len(auto_batch)
        if extra_missing > 0:
            load_all_clicked = st.button(
                f"🕯️ Load All Remaining Hover Charts (+{extra_missing})",
                key=f"load_all_hc_{seg_tag}_{hc_tf}",
                help="Fetch candle history for the remaining filtered rows so every Symbol shows a hover chart.",
            )
        fetch_targets = missing_keys[:240] if load_all_clicked else auto_batch
        if fetch_targets:
            prog = st.progress(0.0, text=f"Loading {tf_disp} hover charts (0/{len(fetch_targets)})...") if len(fetch_targets) >= 8 else None

            def _on_prog(done, tot):
                if prog is not None and tot > 0:
                    prog.progress(min(1.0, done / tot), text=f"Loading {tf_disp} hover charts ({done}/{tot})...")

            fetched = fetch_candles_batch(
                fetch_targets,
                hc_tf,
                access_token,
                provider=api_provider,
                key_map=key_map,
                progress_cb=_on_prog,
            )
            if prog is not None:
                prog.empty()
            for fk, fdf in fetched.items():
                sess_cache[(api_provider, hc_tf, fk)] = fdf

    # Build payload map with O(1) session payload cache (patches LTP/last bar without rebuilding history)
    payload_cache = st.session_state.setdefault("_of_hc_payload_cache", {})
    if len(payload_cache) > 3000:
        payload_cache.clear()
    charts_map = {}
    has_opt_cols = ("OptionType" in df_filtered.columns and "StrikePrice" in df_filtered.columns)
    now_ist = get_ist_now()
    is_live_hm = (now_ist.weekday() < 5 and (9, 15) <= (now_ist.hour, now_ist.minute) <= (15, 35))

    for row in df_filtered.to_dict("records"):
        ik = str(row.get("instrument_key") or "").strip()
        df_c = sess_cache.get((api_provider, hc_tf, ik))
        if df_c is None or not isinstance(df_c, pd.DataFrame) or df_c.empty:
            continue
        rk = _chart_row_key(row)
        sym = str(row.get("Symbol") or "").strip()
        if has_opt_cols:
            sp_raw = row.get("StrikePrice", "")
            try:
                sp_num = float(sp_raw)
                sp_str = str(int(sp_num)) if sp_num.is_integer() else f"{sp_num:g}"
            except (TypeError, ValueError):
                sp_str = str(sp_raw)
            sym_label = f"{sym} {sp_str} {row.get('OptionType', '')}".strip()
        else:
            sym_label = sym

        ref_h = float(row.get("H", 0.0) or 0.0)
        ref_m = float(row.get("M", 0.0) or 0.0)
        ref_c = float(row.get("C", 0.0) or 0.0)
        ref_l = float(row.get("L", 0.0) or 0.0)
        ltp_v = float(row.get("ltp", 0.0) or 0.0)
        pct_v = float(row.get("%P", 0.0) or 0.0)
        prev_c = float(row.get("PrevClose", 0.0) or 0.0)
        last_ts = df_c["timestamp"].iloc[-1]
        pkey = (
            "v2", api_provider, hc_tf, hc_bars, rk, sym_label,
            len(df_c), str(last_ts),
        )
        base_payload = payload_cache.get(pkey)
        if base_payload is None:
            base_payload = build_prev_levels_chart_payload(
                df_c,
                sym_label=sym_label,
                ltp_val=ltp_v,
                pct_val=pct_v,
                ref_h=ref_h,
                ref_m=ref_m,
                ref_c=ref_c,
                ref_l=ref_l,
                prev_close=prev_c,
                tf_label=hc_tf,
                max_bars=hc_bars,
            )
            if base_payload:
                payload_cache[pkey] = base_payload

        if base_payload:
            # Patch live ltp / %P & today's last candle O(1) without mutating cached bars
            if base_payload.get("bars") and (ltp_v != base_payload["ltp"] or pct_v != base_payload["pct"]):
                patched = dict(base_payload)
                patched["ltp"] = round(ltp_v, 2) if ltp_v > 0 else base_payload["ltp"]
                patched["pct"] = round(pct_v, 2)
                if is_live_hm and ltp_v > 0 and pd.Timestamp(last_ts).date() == now_ist.date():
                    new_bars = [b for b in base_payload["bars"]]
                    lb = list(new_bars[-1])
                    lb[3] = round(max(float(lb[3]), ltp_v), 2)
                    lb[4] = round(min(float(lb[4]), ltp_v), 2)
                    lb[5] = round(ltp_v, 2)
                    new_bars[-1] = lb
                    patched["bars"] = new_bars
                charts_map[rk] = patched
            else:
                charts_map[rk] = base_payload

    loaded_keys = len({k for k in unique_keys if (api_provider, hc_tf, k) in sess_cache})
    if show_caption:
        if loaded_keys > 0:
            st.caption(f"🕯️ Hover charts ready: **{loaded_keys}/{len(unique_keys)}** ({tf_disp}) · Hover any underlined **Symbol** for Previous Levels (`1W PH/PM/PC/PL`).")
        elif not access_token:
            st.caption("🕯️ Hover charts: Connect a broker session in the Control Panel (or use cached candles) to inspect `1W PH/PM/PC/PL` charts on hover.")

    return charts_map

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
        charts_map = _prepare_hover_charts_map(df, access_token, api_provider, sf, seg_tag="options")

        color_hcl_percent, color_p_percent, color_m_below_ltp, format_dict = _build_hcl_styling(sf)
        layout_view = sf["layout"]

        chart_w = int(sf.get("hc_width", 720))

        if layout_view == "↔️ Split":
            col1, col2 = st.columns(2)
            with col1:
                _render_side_section(
                    "📈 Calls (CE)", "CE", "of-count-ce",
                    calls_df, display_cols, color_hcl_percent, color_p_percent, color_m_below_ltp, format_dict, THEME,
                    charts_map=charts_map, chart_width=chart_w,
                )

            with col2:
                _render_side_section(
                    "📉 Puts (PE)", "PE", "of-count-pe",
                    puts_df, display_cols, color_hcl_percent, color_p_percent, color_m_below_ltp, format_dict, THEME,
                    charts_map=charts_map, chart_width=chart_w,
                )

        elif layout_view == "📈 CE Max":
            _render_side_section(
                "📈 Calls (CE)", "CE", "of-count-ce",
                calls_df, display_cols, color_hcl_percent, color_p_percent, color_m_below_ltp, format_dict, THEME,
                charts_map=charts_map, chart_width=chart_w,
            )

        elif layout_view == "📉 PE Max":
            _render_side_section(
                "📉 Puts (PE)", "PE", "of-count-pe",
                puts_df, display_cols, color_hcl_percent, color_p_percent, color_m_below_ltp, format_dict, THEME,
                charts_map=charts_map, chart_width=chart_w,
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
        charts_map = _prepare_hover_charts_map(spot_df, access_token, api_provider, sf, seg_tag="spot")

        color_hcl_percent, color_p_percent, color_m_below_ltp, spot_format_dict = _build_hcl_styling(sf, center_zero=True)
        _render_side_section(
            "📈 Spot (F&amp;O Stocks)", "SPOT", "of-count-spot",
            spot_df, display_cols, color_hcl_percent, color_p_percent, color_m_below_ltp, spot_format_dict, THEME,
            charts_map=charts_map, chart_width=int(sf.get("hc_width", 720)),
        )

def _render_hawkeye_table(rows_data, ce_charts, sp_charts, pe_charts, sf, theme):
    """Render HawkEye (CE | SPOT | PE) side-by-side HTML table with single & triple hover charts."""
    if not rows_data:
        st.info("No matching CE / SPOT / PE rows for the current filters.")
        return

    is_dark = (THEME_MODE == "dark")
    t = theme
    hdr_bg = "#1e293b" if is_dark else "#f8fafc"
    row_hover = "rgba(148,163,184,0.12)" if is_dark else "rgba(15,23,42,0.04)"
    ce_hdr_bg = "rgba(16,185,129,0.16)" if is_dark else "rgba(16,185,129,0.10)"
    sp_hdr_bg = "rgba(56,189,248,0.16)" if is_dark else "rgba(37,99,235,0.09)"
    pe_hdr_bg = "rgba(239,68,68,0.16)" if is_dark else "rgba(239,68,68,0.10)"
    pos_col = "#34d399" if is_dark else "#059669"
    neg_col = "#f87171" if is_dark else "#dc2626"
    hc_cfg = _build_hc_theme_colors(is_dark)
    svg_js_lib = _prev_levels_svg_js(hc_cfg)
    chart_w = int(sf.get("hc_width", 720))

    show_tv = bool(sf.get("he_chk_tv", False))
    show_tp = bool(sf.get("he_chk_tp", False))
    show_brk = bool(sf.get("he_chk_broker", False))
    n_sc = int(show_tv) + int(show_tp) + int(show_brk)
    g_span = 3 + n_sc

    def _esc(val):
        return html_lib.escape("" if val is None else str(val), quote=True)

    def _fmt_num(v):
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return "—"
        return f"{float(v):.2f}"

    def _fmt_pct(v):
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return "—"
        return f"{float(v):+.2f}%"

    def _pct_style(v):
        if v is None or (isinstance(v, float) and math.isnan(v)) or float(v) == 0:
            return ""
        col = pos_col if float(v) > 0 else neg_col
        return f' style="color:{col};"'

    def _sort_num(v):
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return ""
        return str(float(v))

    def _sc_tds(tv_v, tp_v, brk_v, add_div):
        out = []
        active_cols = []
        if show_tv:
            active_cols.append(("tv", tv_v))
        if show_tp:
            active_cols.append(("tp", tp_v))
        if show_brk:
            active_cols.append(("brk", brk_v))
        for ci, (kind, val) in enumerate(active_cols):
            div_cls = " td-div" if (add_div and ci == len(active_cols) - 1) else ""
            s_val = str(val or "").strip()
            disp_v = _esc(s_val) if s_val else "—"
            if kind == "tv":
                tv_clean = s_val.rstrip(",").strip()
                tv_attr = f' data-tv="{_esc(tv_clean)}"' if tv_clean else ""
                out.append(f'<td class="td-tv{div_cls}" data-val="{_esc(s_val)}"{tv_attr} title="Right-click for TradingView">{disp_v}</td>')
            else:
                out.append(f'<td class="{div_cls.strip()}" data-val="{_esc(s_val)}">{disp_v}</td>')
        return "".join(out)

    charts_payload = {}
    body_rows = []
    end_div = " td-div" if n_sc == 0 else ""

    for idx, r in enumerate(rows_data, start=1):
        rid = str(idx - 1)
        sym = str(r["sym"])
        ce_k = str(r.get("ce_key") or "")
        sp_k = str(r.get("sp_key") or "")
        pe_k = str(r.get("pe_key") or "")
        c_ce = ce_charts.get(ce_k)
        c_sp = sp_charts.get(sp_k)
        c_pe = pe_charts.get(pe_k)
        charts_payload[rid] = {"ce": c_ce, "sp": c_sp, "pe": c_pe, "sym": sym}

        ce_strk = r.get("ce_strike")
        pe_strk = r.get("pe_strike")
        ce_strk_lbl = f"{float(ce_strk):g}" if (ce_strk is not None and not (isinstance(ce_strk, float) and math.isnan(ce_strk))) else "—"
        pe_strk_lbl = f"{float(pe_strk):g}" if (pe_strk is not None and not (isinstance(pe_strk, float) and math.isnan(pe_strk))) else "—"
        ce_cls = "td-num td-hover" if c_ce else "td-num"
        sp_cls = "td-sym td-hover" if (c_ce or c_sp or c_pe) else "td-sym"
        pe_cls = "td-num td-hover" if c_pe else "td-num"

        ce_sc_html = _sc_tds(r.get("ce_tv", ""), r.get("ce_tp", ""), r.get("ce_brk", ""), add_div=True)
        sp_sc_html = _sc_tds(r.get("sp_tv", ""), r.get("sp_tp", ""), r.get("sp_brk", ""), add_div=True)
        pe_sc_html = _sc_tds(r.get("pe_tv", ""), r.get("pe_tp", ""), r.get("pe_brk", ""), add_div=False)

        ce_inner = f'<span class="sym-hover">{_esc(ce_strk_lbl)}</span>' if c_ce else _esc(ce_strk_lbl)
        sp_inner = f'<span class="sym-hover">{_esc(sym)}</span>' if (c_ce or c_sp or c_pe) else _esc(sym)
        pe_inner = f'<span class="sym-hover">{_esc(pe_strk_lbl)}</span>' if c_pe else _esc(pe_strk_lbl)

        body_rows.append(
            f'<tr data-rid="{rid}">'
            f'<td class="td-sr" data-val="{idx}">{idx}</td>'
            f'<td class="{ce_cls}" data-rid="{rid}" data-mode="ce" data-val="{_sort_num(ce_strk)}">{ce_inner}</td>'
            f'<td class="td-num" data-val="{_sort_num(r.get("ce_ltp"))}">{_fmt_num(r.get("ce_ltp"))}</td>'
            f'<td class="td-num{end_div}"{_pct_style(r.get("ce_pct"))} data-val="{_sort_num(r.get("ce_pct"))}">{_fmt_pct(r.get("ce_pct"))}</td>'
            f'{ce_sc_html}'
            f'<td class="{sp_cls}" data-rid="{rid}" data-mode="all" data-val="{_esc(sym)}">{sp_inner}</td>'
            f'<td class="td-num" data-val="{_sort_num(r.get("sp_ltp"))}">{_fmt_num(r.get("sp_ltp"))}</td>'
            f'<td class="td-num{end_div}"{_pct_style(r.get("sp_pct"))} data-val="{_sort_num(r.get("sp_pct"))}">{_fmt_pct(r.get("sp_pct"))}</td>'
            f'{sp_sc_html}'
            f'<td class="{pe_cls}" data-rid="{rid}" data-mode="pe" data-val="{_sort_num(pe_strk)}">{pe_inner}</td>'
            f'<td class="td-num" data-val="{_sort_num(r.get("pe_ltp"))}">{_fmt_num(r.get("pe_ltp"))}</td>'
            f'<td class="td-num"{_pct_style(r.get("pe_pct"))} data-val="{_sort_num(r.get("pe_pct"))}">{_fmt_pct(r.get("pe_pct"))}</td>'
            f'{pe_sc_html}'
            f'</tr>'
        )

    sub_ths = []
    _col_i = 1
    def _add_sub(label, dtype, extra_cls="", style_s=""):
        nonlocal _col_i
        cls_a = f' class="{extra_cls.strip()}"' if extra_cls.strip() else ""
        st_a = f' style="{style_s}"' if style_s else ""
        sub_ths.append(f'<th data-col="{_col_i}" data-type="{dtype}"{cls_a}{st_a}>{label}</th>')
        _col_i += 1
    def _add_sc_ths(add_div):
        sc_lbls = []
        if show_tv:
            sc_lbls.append("TV Scrip")
        if show_tp:
            sc_lbls.append("TP Scrip")
        if show_brk:
            sc_lbls.append("Broker Scrip")
        for si, sl in enumerate(sc_lbls):
            _add_sub(sl, "str", "th-div" if (add_div and si == len(sc_lbls) - 1) else "")
    _add_sub("Strike", "num")
    _add_sub("LTP", "num")
    _add_sub("%P", "num", "th-div" if n_sc == 0 else "")
    _add_sc_ths(True)
    _add_sub("Symbol", "str", "", "text-align:left;")
    _add_sub("LTP", "num")
    _add_sub("%P", "num", "th-div" if n_sc == 0 else "")
    _add_sc_ths(True)
    _add_sub("Strike", "num")
    _add_sub("LTP", "num")
    _add_sub("%P", "num")
    _add_sc_ths(False)

    tbl_max_h = min(780, max(340, 74 + len(rows_data) * 33))
    iframe_h = min(920, max(540, 86 + len(rows_data) * 33))
    charts_json = json.dumps(charts_payload, separators=(",", ":")).replace("</", "<\\/")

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
    font-size: 13px;
  }}
  .wrap {{
    width: 100%;
    max-height: {tbl_max_h}px;
    overflow: auto;
    border: 1px solid {t['border']};
    border-radius: 10px;
    background: {t['surface']};
  }}
  table.he {{ width: 100%; border-collapse: collapse; table-layout: auto; }}
  table.he thead tr.grp th {{
    position: sticky; top: 0; z-index: 6;
    font-size: 11.5px; font-weight: 800; letter-spacing: 0.3px;
    padding: 6px 10px;
    border-bottom: 1px solid {t['border']};
    border-right: 1px solid {t['border']};
    text-align: center; white-space: nowrap;
  }}
  table.he thead tr.sub th {{
    position: sticky; top: 28px; z-index: 5;
    background: {hdr_bg}; color: {t['text']};
    font-weight: 700; font-size: 11.5px;
    padding: 6px 9px;
    border-bottom: 1px solid {t['border']};
    border-right: 1px solid {t['border']};
    text-align: center; white-space: nowrap;
    cursor: pointer; user-select: none;
  }}
  table.he thead th:last-child, table.he tbody td:last-child {{ border-right: none; }}
  table.he thead tr.grp th.g-ce {{ background: {ce_hdr_bg}; color: {pos_col}; }}
  table.he thead tr.grp th.g-sp {{ background: {sp_hdr_bg}; color: {t['text']}; }}
  table.he thead tr.grp th.g-pe {{ background: {pe_hdr_bg}; color: {neg_col}; }}
  table.he tbody td {{
    padding: 5px 9px;
    border-bottom: 1px solid {t['border']};
    border-right: 1px solid {t['border']};
    font-weight: 600; font-size: 13px;
    white-space: nowrap; height: 32px;
    cursor: default; user-select: none; -webkit-user-select: none;
  }}
  table.he tbody td.td-hover {{ cursor: pointer; }}
  table.he tbody td.td-hover .sym-hover {{
    border-bottom: 1px dashed {"rgba(148,163,184,0.55)" if is_dark else "rgba(37,99,235,0.48)"};
    padding-bottom: 1px;
  }}
  table.he tbody td.cell-sel {{ box-shadow: inset 0 0 0 9999px {"rgba(56,189,248,0.24)" if is_dark else "rgba(37,99,235,0.16)"} !important; }}
  table.he tbody td.cell-anchor {{ outline: 2px solid {"#38bdf8" if is_dark else "#2563eb"}; outline-offset: -2px; }}
  table.he tbody td.td-div, table.he thead th.th-div {{ border-right: 2px solid {t['border']}; }}
  table.he tbody tr:last-child td {{ border-bottom: none; }}
  table.he tbody tr:hover td {{ box-shadow: inset 0 0 0 9999px {row_hover}; }}
  table.he tbody td.td-sr {{ text-align: center; opacity: 0.65; font-size: 12px; width: 38px; font-variant-numeric: tabular-nums; }}
  table.he tbody td.td-num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  table.he tbody td.td-sym {{ text-align: left; font-weight: 800; }}
  table.he tbody td.td-tv {{ cursor: context-menu; }}
  th.sort-asc::after {{ content: " ▲"; font-size: 10px; opacity: 0.7; }}
  th.sort-desc::after {{ content: " ▼"; font-size: 10px; opacity: 0.7; }}
  #he-popup {{
    position: fixed; display: none; z-index: 9999; padding: 3px; border-radius: 8px;
    background: {hc_cfg['bg']}; border: 1px solid {hc_cfg['border']};
    box-shadow: {"0 20px 50px rgba(0,0,0,0.68)" if is_dark else "0 16px 40px rgba(15,23,42,0.22)"};
    pointer-events: none; overflow: hidden;
  }}
  .he-row {{ display: flex; flex-direction: row; align-items: stretch; gap: 0; }}
  .he-panel {{ line-height: 0; }}
  .he-panel + .he-panel {{ border-left: 1px solid {hc_cfg['border']}; }}
  .he-empty {{
    display: flex; align-items: center; justify-content: center; text-align: center;
    padding: 14px; font-size: 11px; font-weight: 600; color: {hc_cfg['muted']};
  }}
  #he-copy-toast {{
    position: fixed; bottom: 12px; right: 14px; z-index: 10060; display: none;
    background: {"#0ea5e9" if is_dark else "#1d4ed8"}; color: #fff; font-size: 11.5px; font-weight: 700;
    padding: 5px 10px; border-radius: 6px; box-shadow: 0 6px 18px rgba(0,0,0,0.22); pointer-events: none;
  }}
  #he-ctx-menu {{
    position: fixed; display: none; z-index: 10050; min-width: 196px;
    background: {hc_cfg['bg']}; color: {t['text']}; border: 1px solid {t['border']};
    border-radius: 8px; padding: 5px; font-size: 12px;
    box-shadow: {"0 14px 36px rgba(0,0,0,0.55)" if is_dark else "0 12px 32px rgba(15,23,42,0.18)"};
  }}
  #he-ctx-menu .ctx-hdr {{
    padding: 4px 8px 6px; margin-bottom: 3px; border-bottom: 1px solid {t['border']};
    font-weight: 800; font-size: 11px; opacity: 0.8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }}
  #he-ctx-menu a, #he-ctx-menu button {{
    display: flex; align-items: center; gap: 7px; width: 100%; padding: 6px 8px;
    border: none; border-radius: 5px; background: transparent; color: {t['text']};
    text-decoration: none; font-family: inherit; font-size: 12px; font-weight: 600; text-align: left; cursor: pointer;
  }}
  #he-ctx-menu a:hover, #he-ctx-menu button:hover {{ background: {"rgba(56,189,248,0.18)" if is_dark else "rgba(37,99,235,0.10)"}; }}
</style>
</head>
<body>
<div class="wrap">
  <table class="he" id="hetbl">
    <thead>
      <tr class="grp">
        <th rowspan="2" style="background:{hdr_bg};cursor:pointer;" data-col="0" data-type="num">Sr.</th>
        <th colspan="{g_span}" class="g-ce th-div">📈 CE (Calls)</th>
        <th colspan="{g_span}" class="g-sp th-div">🏢 SPOT (Equity)</th>
        <th colspan="{g_span}" class="g-pe">📉 PE (Puts)</th>
      </tr>
      <tr class="sub">{"".join(sub_ths)}</tr>
    </thead>
    <tbody>{"".join(body_rows)}</tbody>
  </table>
</div>
<div id="he-popup"></div>
<div id="he-ctx-menu"></div>
<div id="he-copy-toast"></div>
<script>
(function() {{
  const CHARTS = {charts_json};
  const HC_WIDTH = {chart_w};
  const popup = document.getElementById("he-popup");
  const tbl = document.getElementById("hetbl");
  const tbody = tbl.querySelector("tbody");
  const heCtx = document.getElementById("he-ctx-menu");
  const heToast = document.getElementById("he-copy-toast");
  let curMode = "all", anchorPos = null, focusPos = null, isDragging = false, toastTimer = null, hideTimer = null;

  function escXml(s) {{
    return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
  }}
{svg_js_lib}

  function showHePopup(rid, mode, x, y) {{
    const ch = CHARTS[rid];
    if (!ch || !popup) return;
    if (hideTimer) {{ clearTimeout(hideTimer); hideTimer = null; }}
    curMode = mode || "all";
    const vw = window.innerWidth, vh = window.innerHeight;
    const ceBg = {"'rgba(16,185,129,0.14)'" if is_dark else "'rgba(16,185,129,0.08)'"};
    const spBg = {"'rgba(56,189,248,0.14)'" if is_dark else "'rgba(37,99,235,0.07)'"};
    const peBg = {"'rgba(239,68,68,0.14)'" if is_dark else "'rgba(239,68,68,0.08)'"};
    if (curMode === "ce") {{
      const pw = Math.max(260, Math.min(HC_WIDTH, vw - 18));
      const pH = Math.min(460, Math.max(220, Math.min(Math.round(pw * 0.52), vh - 78)));
      popup.innerHTML = '<div class="he-row"><div class="he-panel">' + renderPrevLevelsSvg(ch.ce, pw, pH, ceBg, ch.sym + " CE") + '</div></div>';
    }} else if (curMode === "pe") {{
      const pw = Math.max(260, Math.min(HC_WIDTH, vw - 18));
      const pH = Math.min(460, Math.max(220, Math.min(Math.round(pw * 0.52), vh - 78)));
      popup.innerHTML = '<div class="he-row"><div class="he-panel">' + renderPrevLevelsSvg(ch.pe, pw, pH, peBg, ch.sym + " PE") + '</div></div>';
    }} else {{
      const pw = Math.max(220, Math.min(Math.max(260, Math.min(460, HC_WIDTH)), Math.floor((vw - 20) / 3)));
      const pH = Math.min(340, Math.max(200, Math.min(Math.round(pw * 0.72), vh - 78)));
      popup.innerHTML = '<div class="he-row">' +
        '<div class="he-panel">' + renderPrevLevelsSvg(ch.ce, pw, pH, ceBg, ch.sym + " CE") + '</div>' +
        '<div class="he-panel">' + renderPrevLevelsSvg(ch.sp, pw, pH, spBg, ch.sym + " SPOT") + '</div>' +
        '<div class="he-panel">' + renderPrevLevelsSvg(ch.pe, pw, pH, peBg, ch.sym + " PE") + '</div>' +
        '</div>';
    }}
    popup.style.display = "block";
    moveHePopup(x, y);
  }}
  function moveHePopup(x, y) {{
    const pw = popup.offsetWidth || 500, ph = popup.offsetHeight || 340;
    const vw = window.innerWidth, vh = window.innerHeight;
    let left, top;
    if (curMode === "ce" || curMode === "pe") {{
      left = x + 18;
      if (left + pw > vw - 8) left = x - pw - 14;
      if (left < 6) left = Math.max(4, Math.min(vw - pw - 4, Math.floor((vw - pw) / 2)));
      top = y - Math.floor(ph * 0.35);
      if (top + ph > vh - 6) top = vh - ph - 6;
      if (top < 6) top = 6;
    }} else {{
      left = Math.max(4, Math.min(vw - pw - 4, Math.floor((vw - pw) / 2)));
      top = y + 20;
      if (top + ph > vh - 6) top = y - ph - 14;
      if (top < 6) top = Math.max(6, Math.floor((vh - ph) / 2));
    }}
    popup.style.left = Math.round(left) + "px";
    popup.style.top = Math.round(top) + "px";
  }}
  function hideHePopupSoon() {{
    if (hideTimer) clearTimeout(hideTimer);
    hideTimer = setTimeout(function() {{ if (popup) popup.style.display = "none"; }}, 70);
  }}
  tbody.addEventListener("mouseover", function(e) {{
    const td = e.target.closest("td.td-hover");
    if (!td) return;
    showHePopup(td.getAttribute("data-rid"), td.getAttribute("data-mode"), e.clientX, e.clientY);
  }});
  tbody.addEventListener("mousemove", function(e) {{
    const td = e.target.closest("td.td-hover");
    if (!td) {{ if (popup) popup.style.display = "none"; return; }}
    if (popup && popup.style.display === "block") moveHePopup(e.clientX, e.clientY);
  }});
  tbody.addEventListener("mouseout", function(e) {{
    const td = e.target.closest("td.td-hover");
    if (!td) return;
    if (!td.contains(e.relatedTarget)) hideHePopupSoon();
  }});
  tbody.addEventListener("mouseleave", hideHePopupSoon);

  function showHeToast(msg) {{
    heToast.textContent = msg; heToast.style.display = "block";
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function() {{ heToast.style.display = "none"; }}, 1200);
  }}
  function hideHeCtx() {{ heCtx.style.display = "none"; }}
  tbody.addEventListener("contextmenu", function(e) {{
    const td = e.target.closest("td.td-tv");
    if (!td) return;
    const sym = String(td.getAttribute("data-tv") || td.textContent || "").trim().replace(/,+$/, "").trim();
    if (!sym || sym === "—") return;
    e.preventDefault(); e.stopPropagation(); popup.style.display = "none";
    const chartUrl = "https://in.tradingview.com/chart/?symbol=" + encodeURIComponent(sym);
    heCtx.innerHTML =
      '<div class="ctx-hdr">' + escXml(sym) + '</div>' +
      '<a href="' + chartUrl + '" target="_blank" rel="noopener noreferrer" data-ctx-close="1">📈 Open Chart</a>' +
      '<button type="button" data-ctx-copy="' + escXml(sym) + '">📋 Copy Ticker</button>';
    heCtx.style.display = "block";
    const mw = heCtx.offsetWidth || 205, mh = heCtx.offsetHeight || 95;
    let left = e.clientX + 4, top = e.clientY + 4;
    if (left + mw > window.innerWidth - 6) left = Math.max(6, e.clientX - mw - 4);
    if (top + mh > window.innerHeight - 6) top = Math.max(6, e.clientY - mh - 4);
    heCtx.style.left = left + "px"; heCtx.style.top = top + "px";
  }});
  heCtx.addEventListener("click", function(e) {{
    const btn = e.target.closest("[data-ctx-copy]");
    if (btn) {{
      const txt = btn.getAttribute("data-ctx-copy") || "";
      const ta = document.createElement("textarea");
      ta.value = txt; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.focus(); ta.select();
      try {{ document.execCommand("copy"); showHeToast("Copied " + txt); }} catch (_) {{}}
      document.body.removeChild(ta); hideHeCtx(); return;
    }}
    if (e.target.closest("[data-ctx-close]")) setTimeout(hideHeCtx, 30);
  }});
  document.addEventListener("mousedown", function(e) {{ if (!heCtx.contains(e.target)) hideHeCtx(); }});
  document.querySelector(".wrap").addEventListener("scroll", hideHeCtx, {{ passive: true }});

  function getCellPos(td) {{
    if (!td || !td.parentElement) return null;
    const rows = Array.from(tbody.querySelectorAll("tr"));
    const r = rows.indexOf(td.parentElement), c = td.cellIndex;
    return (r < 0 || c < 0) ? null : {{ r: r, c: c }};
  }}
  function clearSel() {{
    tbody.querySelectorAll("td.cell-sel, td.cell-anchor").forEach(function(el) {{ el.classList.remove("cell-sel", "cell-anchor"); }});
    anchorPos = null; focusPos = null;
  }}
  function applySel() {{
    tbody.querySelectorAll("td.cell-sel, td.cell-anchor").forEach(function(el) {{ el.classList.remove("cell-sel", "cell-anchor"); }});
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
  function copySel(ev) {{
    if (!anchorPos || !focusPos) return;
    const r1 = Math.min(anchorPos.r, focusPos.r), r2 = Math.max(anchorPos.r, focusPos.r);
    const c1 = Math.min(anchorPos.c, focusPos.c), c2 = Math.max(anchorPos.c, focusPos.c);
    const rows = tbody.querySelectorAll("tr"), lines = []; let count = 0;
    for (let r = r1; r <= r2; r++) {{
      const tr = rows[r]; if (!tr) continue;
      const vals = [];
      for (let c = c1; c <= c2; c++) {{ const cell = tr.children[c]; if (cell) {{ vals.push(cell.textContent.trim()); count++; }} }}
      lines.push(vals.join("\\t"));
    }}
    if (!count) return;
    const txt = lines.join("\\n");
    if (ev && ev.clipboardData) {{ ev.preventDefault(); ev.clipboardData.setData("text/plain", txt); showHeToast("Copied " + count + (count === 1 ? " cell" : " cells")); return; }}
    const ta = document.createElement("textarea"); ta.value = txt; ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.focus(); ta.select();
    try {{ if (document.execCommand("copy")) showHeToast("Copied " + count + (count === 1 ? " cell" : " cells")); }} catch (_) {{}}
    document.body.removeChild(ta);
  }}
  tbody.addEventListener("mousedown", function(e) {{
    if (e.button !== 0) return;
    const td = e.target.closest("td"); if (!td) return;
    const pos = getCellPos(td); if (!pos) return;
    e.preventDefault(); window.focus();
    if (e.shiftKey && anchorPos) focusPos = pos; else {{ anchorPos = pos; focusPos = pos; isDragging = true; }}
    applySel();
  }});
  tbody.addEventListener("mouseenter", function(e) {{
    if (!isDragging || !anchorPos) return;
    const td = e.target.closest("td"); if (!td) return;
    const pos = getCellPos(td); if (!pos) return;
    focusPos = pos; applySel();
  }}, true);
  document.addEventListener("mouseup", function() {{ isDragging = false; }});
  document.addEventListener("keydown", function(e) {{
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "c") {{ if (anchorPos && focusPos) {{ e.preventDefault(); copySel(null); }} }}
    else if (e.key === "Escape") {{ clearSel(); hideHeCtx(); }}
  }});
  document.addEventListener("copy", function(e) {{ if (anchorPos && focusPos) copySel(e); }});

  let sortCol = -1, sortAsc = false;
  tbl.querySelectorAll("thead th[data-col]").forEach(function(th) {{
    th.addEventListener("click", function() {{
      clearSel();
      const col = parseInt(th.getAttribute("data-col"), 10);
      const isNum = th.getAttribute("data-type") === "num";
      if (sortCol === col) sortAsc = !sortAsc; else {{ sortCol = col; sortAsc = !isNum; }}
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

def display_hawkeye_chain(df_options, df_spot, access_token, api_provider="Definedge", client_id="", ws_creds=None, filters=None, fetch_live=True):
    """Render HawkEye CE | SPOT | PE comparison dashboard with shared live LTP, candles & triple hover charts."""
    if df_options.empty:
        st.info("No Options data to display. Fetch or upload '3. Reference Bhavcopy' in the Control Panel.")
        return

    sf = filters if filters is not None else st.session_state.get("saved_filters", dict(DEFAULT_FILTERS))
    opt_df = df_options.copy()

    # Apply Strike / Lot / Search scoping BEFORE fetching LTP or candles (fast like Q-Trendfilter!)
    q_txt = str(sf.get("search", "") or "").strip().lower()
    if q_txt:
        opt_df = opt_df[opt_df["Symbol"].astype(str).str.lower().str.contains(q_txt, regex=False)].copy()
    ms_raw = str(sf.get("min_strike", "") or "").strip()
    if ms_raw and "StrikePrice" in opt_df.columns:
        try:
            opt_df = opt_df[opt_df["StrikePrice"] >= float(ms_raw)].copy()
        except ValueError:
            pass
    ml_raw = str(sf.get("max_lot", "") or "").strip()
    if ml_raw and "Lot Size" in opt_df.columns:
        try:
            opt_df = opt_df[opt_df["Lot Size"] <= float(ml_raw)].copy()
        except ValueError:
            pass

    if opt_df.empty:
        st.info("No matching symbols for the current HawkEye filters.")
        return

    opt_df = _resolve_ltp_series(opt_df, access_token, api_provider, client_id, ws_creds, fetch_live, "ltp_snapshot_options")
    opt_df = _enrich_hcl_metrics(opt_df, diff_mode=sf.get("diff_mode", "C - L"), center_zero=False)

    he_syms = sorted(opt_df["Symbol"].dropna().astype(str).unique().tolist())
    sp_df = pd.DataFrame()
    if df_spot is not None and not df_spot.empty:
        sp_df = df_spot[df_spot["Symbol"].astype(str).isin(he_syms)].copy()
        if not sp_df.empty:
            sp_df = _resolve_ltp_series(sp_df, access_token, api_provider, client_id, ws_creds, fetch_live, "ltp_snapshot_spot")
            sp_df = _enrich_hcl_metrics(sp_df, diff_mode=sf.get("diff_mode", "C - L"), center_zero=True)

    ce_df = opt_df[opt_df["OptionType"] == "CE"].copy()
    pe_df = opt_df[opt_df["OptionType"] == "PE"].copy()

    ce_charts = _prepare_hover_charts_map(ce_df, access_token, api_provider, sf, seg_tag="he_ce", show_caption=False) if not ce_df.empty else {}
    sp_charts = _prepare_hover_charts_map(sp_df, access_token, api_provider, sf, seg_tag="he_sp", show_caption=False) if not sp_df.empty else {}
    pe_charts = _prepare_hover_charts_map(pe_df, access_token, api_provider, sf, seg_tag="he_pe", show_caption=False) if not pe_df.empty else {}

    ce_by_sym = {str(r["Symbol"]): r for r in ce_df.to_dict("records")}
    pe_by_sym = {str(r["Symbol"]): r for r in pe_df.to_dict("records")}
    sp_by_sym = {str(r["Symbol"]): r for r in sp_df.to_dict("records")} if not sp_df.empty else {}

    combined = []
    ce_ld = sp_ld = pe_ld = 0
    for sym in he_syms:
        ce_r = ce_by_sym.get(sym, {})
        pe_r = pe_by_sym.get(sym, {})
        sp_r = sp_by_sym.get(sym, {})
        ce_k = _chart_row_key(ce_r) if ce_r else ""
        sp_k = _chart_row_key(sp_r) if sp_r else ""
        pe_k = _chart_row_key(pe_r) if pe_r else ""
        if ce_k and ce_k in ce_charts:
            ce_ld += 1
        if sp_k and sp_k in sp_charts:
            sp_ld += 1
        if pe_k and pe_k in pe_charts:
            pe_ld += 1
        combined.append({
            "sym": sym,
            "ce_key": ce_k,
            "ce_strike": ce_r.get("StrikePrice"),
            "ce_ltp": ce_r.get("ltp"),
            "ce_pct": ce_r.get("%P"),
            "ce_tv": str(ce_r.get("Tradingview Scrip", "") or ""),
            "ce_tp": str(ce_r.get("Trade Point Scrip", "") or ""),
            "ce_brk": str(ce_r.get("Broker Scrip", "") or ""),
            "sp_key": sp_k,
            "sp_ltp": sp_r.get("ltp"),
            "sp_pct": sp_r.get("%P"),
            "sp_tv": str(sp_r.get("Tradingview Scrip", f"NSE:{sym},") or f"NSE:{sym},"),
            "sp_tp": str(sp_r.get("Trade Point Scrip", f"{sym}-EQ") or f"{sym}-EQ"),
            "sp_brk": str(sp_r.get("Broker Scrip", f"{sym} EQ") or f"{sym} EQ"),
            "pe_key": pe_k,
            "pe_strike": pe_r.get("StrikePrice"),
            "pe_ltp": pe_r.get("ltp"),
            "pe_pct": pe_r.get("%P"),
            "pe_tv": str(pe_r.get("Tradingview Scrip", "") or ""),
            "pe_tp": str(pe_r.get("Trade Point Scrip", "") or ""),
            "pe_brk": str(pe_r.get("Broker Scrip", "") or ""),
        })

    sort_opt = str(sf.get("sort_by", "%P"))
    if sort_opt == "Symbol":
        combined.sort(key=lambda r: r["sym"])
    elif sort_opt == "ltp":
        combined.sort(key=lambda r: float(r["sp_ltp"]) if (r["sp_ltp"] is not None and not math.isnan(float(r["sp_ltp"]))) else -1e18, reverse=True)
    else:
        combined.sort(key=lambda r: float(r["sp_pct"]) if (r["sp_pct"] is not None and not math.isnan(float(r["sp_pct"]))) else -1e18, reverse=True)

    hc_tf = str(sf.get("hc_tf", "15"))
    tf_disp = "1D" if hc_tf.upper() in ("D", "1D") else f"{hc_tf}m"
    dl_timestamp = get_ist_now().strftime("%Y-%m-%d_%H-%M-%S")
    csv_export_df = pd.DataFrame([{
        "Symbol": r["sym"],
        "CE Strike": r["ce_strike"], "CE LTP": r["ce_ltp"], "CE %P": r["ce_pct"],
        "Spot LTP": r["sp_ltp"], "Spot %P": r["sp_pct"],
        "PE Strike": r["pe_strike"], "PE LTP": r["pe_ltp"], "PE %P": r["pe_pct"],
    } for r in combined])
    csv_bytes = csv_export_df.to_csv(index=False).encode("utf-8") if not csv_export_df.empty else b""

    with st.container(horizontal=True, vertical_alignment="center", gap="small", key="side_hdr_row_hawkeye"):
        st.markdown(
            f'<div class="of-side-header of-side-header-spot">'
            f'<span class="of-side-title">🦅 HawkEye (CE · SPOT · PE) · TF: {tf_disp}</span>'
            f'<span class="of-count-spot">{len(combined)} symbols · Charts: CE {ce_ld} · SPOT {sp_ld} · PE {pe_ld}</span></div>',
            unsafe_allow_html=True,
            width="stretch",
        )
        st.download_button(
            "📥 CSV",
            data=csv_bytes,
            file_name=f"HawkEye_{dl_timestamp}.csv",
            mime="text/csv",
            key="download_hawkeye_csv_btn",
            disabled=csv_export_df.empty,
            help=f"Download as HawkEye_{dl_timestamp}.csv",
        )

    _render_hawkeye_table(combined, ce_charts, sp_charts, pe_charts, sf, THEME)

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
    pre_active_segment = "Spot" if pre_seg == "📈 Spot" else ("HawkEye" if pre_seg == "🦅 HawkEye" else "Options")

    if api_provider == "Upstox" or access_token:
        render_header(
            target_exp,
            provider=api_provider,
            is_live=bool(access_token),
            active_segment=pre_active_segment,
        )

        seg_c1, seg_c2 = st.columns([5.2, 1.0], vertical_alignment="center")
        with seg_c1:
            seg_val = st.radio(
                "Segment",
                options=["⚡ Options", "📈 Spot", "🦅 HawkEye"],
                index=0,
                horizontal=True,
                key="active_segment_ctrl",
                label_visibility="collapsed",
            )
        with seg_c2:
            if st.button("🔄 Refresh", key="top_hover_refresh_btn", help="Clear hover cache & refresh live LTP + charts", use_container_width=True):
                st.session_state.pop("_of_hc_payload_cache", None)
                st.session_state.pop("hover_candle_cache", None)
                st.session_state["force_refresh_ltp"] = True
                st.rerun()
        active_segment = "Spot" if seg_val == "📈 Spot" else ("HawkEye" if seg_val == "🦅 HawkEye" else "Options")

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
        elif active_segment == "Spot":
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
            if has_ref_bhav:
                df_spot_he = pd.DataFrame()
                cm_prev_mtime = 0
                if has_cm_bhav:
                    cm_daily_file = FILES['CM_Daily_Bhavcopy'] if os.path.exists(FILES['CM_Daily_Bhavcopy']) else None
                    use_custom_cm_prev = st.session_state.get("use_cm_prev_bhav_check", bool(meta_now.get("USE_CM_PREV_BHAV", False)))
                    cm_prev_file = (FILES['CM_Prev_Bhavcopy'] if os.path.exists(FILES['CM_Prev_Bhavcopy']) else None) if use_custom_cm_prev else cm_daily_file
                    df_spot_he = process_cm_bhavcopy(FILES['CM_Bhavcopy'], nse_json_df, nse_eq_df, prev_cm_file=cm_prev_file)
                    cm_prev_mtime = os.path.getmtime(cm_prev_file) if cm_prev_file else 0
                data_context_key = (
                    "HawkEye",
                    target_expiry_idx,
                    strike_file,
                    prev_file_path,
                    os.path.getmtime(FILES['Ref_Bhavcopy']),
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
                def show_hawkeye_dashboard():
                    outer_ran = st.session_state.pop('_outer_ran', False)
                    need_fetch = st.session_state.pop('_need_ltp_fetch', False)
                    should_fetch_live = need_fetch or (not outer_ran)
                    display_hawkeye_chain(
                        df_wh,
                        df_spot_he,
                        access_token,
                        api_provider=api_provider,
                        client_id=client_id,
                        ws_creds=ws_creds,
                        filters=st.session_state.get("saved_filters", dict(DEFAULT_FILTERS)),
                        fetch_live=should_fetch_live,
                    )

                show_hawkeye_dashboard()
            else:
                st.warning("Bhavcopy file not found. Check 'Options' in the Control Panel to fetch or upload '3. Reference Bhavcopy'.")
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
