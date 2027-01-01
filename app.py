"""
LinguaFlow — AI Language Translator
Minimalist dark charcoal & champagne-beige AI translation dashboard built with
Streamlit, deep-translator (Google Translate), and gTTS (Text-to-Speech).
"""

from __future__ import annotations

import html
import io
import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import requests
import streamlit as st
import streamlit.components.v1 as components
from deep_translator import GoogleTranslator
from deep_translator.exceptions import (
    LanguageNotSupportedException,
    NotValidPayload,
    RequestError,
    TooManyRequests,
)
from gtts import gTTS
from gtts.lang import tts_langs

# ---------------------------------------------------------------------------
# Constants & Configuration
# ---------------------------------------------------------------------------
MAX_CHARS = 5000
AUTO_DETECT_LABEL = "Auto-Detect"

st.set_page_config(
    page_title="LinguaFlow | AI Language Translator",
    page_icon=":material/translate:",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Lucide-style SVG icons (monochrome, stroke="currentColor")
SVG_GLOBE = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
    'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/>'
    '<path d="M2 12h20"/></svg>'
)
SVG_SPARKLES = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="13" height="13" '
    'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M9.937 15.5A2 2 0 0 0 8.5 14.063l-6.135-1.582a.5.5 0 0 1 0-.962L8.5 9.936A2 2 0 0 0 9.937 8.5l1.582-6.135a.5.5 0 0 1 .963 0L14.063 8.5A2 2 0 0 0 15.5 9.937l6.135 1.581a.5.5 0 0 1 0 .964L15.5 14.063a2 2 0 0 0-1.437 1.437l-1.582 6.135a.5.5 0 0 1-.963 0z"/></svg>'
)
SVG_CHECK_CIRCLE = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" '
    'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m9 11 3 3L22 4"/></svg>'
)
SVG_COPY = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" '
    'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<rect width="14" height="14" x="8" y="8" rx="2" ry="2"/>'
    '<path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>'
)


# ---------------------------------------------------------------------------
# Cached Data & Backend Helpers
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def get_supported_languages() -> Dict[str, str]:
    """Fetch supported languages from GoogleTranslator as {Title Name: code}."""
    raw_langs = GoogleTranslator().get_supported_languages(as_dict=True)
    return {name.title(): code for name, code in sorted(raw_langs.items())}


@st.cache_data(show_spinner=False)
def get_tts_languages() -> Dict[str, str]:
    """Return languages supported by gTTS as {code: name}."""
    return tts_langs()


def resolve_tts_code(lang_code: str) -> Optional[str]:
    """Match a deep-translator language code to a valid gTTS language code."""
    supported_tts = get_tts_languages()
    if lang_code in supported_tts:
        return lang_code
    lower_code = lang_code.lower()
    if lower_code in supported_tts:
        return lower_code
    base_code = lower_code.split("-")[0]
    if base_code in supported_tts:
        return base_code
    return None


def _translate_via_google_gtx(
    text: str,
    source_lang_code: str,
    target_lang_code: str,
) -> Optional[str]:
    """Fallback to Google Translate's JSON endpoint (client=gtx) on HTTP 429."""
    response = requests.get(
        "https://translate.googleapis.com/translate_a/single",
        params={
            "client": "gtx",
            "sl": source_lang_code,
            "tl": target_lang_code,
            "dt": "t",
            "q": text,
        },
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()
    if not payload or not payload[0]:
        return None
    return "".join(segment[0] for segment in payload[0] if segment and segment[0])


def translate_text(
    text: str,
    source_lang_code: str,
    target_lang_code: str,
) -> Tuple[Optional[str], Optional[str]]:
    """Translate input text using GoogleTranslator with gtx fallback on rate limits."""
    cleaned_text = text.strip()
    if not cleaned_text:
        return None, "Please enter some text to translate."

    if len(cleaned_text) > MAX_CHARS:
        return None, f"Input exceeds the {MAX_CHARS:,} character limit."

    try:
        translator = GoogleTranslator(source=source_lang_code, target=target_lang_code)
        result = translator.translate(cleaned_text)
        if not result:
            return None, "The translation service returned an empty response. Please try again."
        return result, None
    except TooManyRequests:
        try:
            fallback_result = _translate_via_google_gtx(
                cleaned_text,
                source_lang_code,
                target_lang_code,
            )
            if fallback_result:
                return fallback_result, None
        except requests.RequestException:
            pass
        return None, "Rate limit reached. Please wait a few seconds and try again."
    except LanguageNotSupportedException:
        return None, "One of the selected languages is not supported by the translation engine."
    except NotValidPayload:
        return None, "The provided text could not be processed. Please check your input."
    except RequestError:
        return None, "Network error while contacting Google Translate. Check your internet connection."
    except Exception as exc:  # noqa: BLE001
        return None, f"Translation failed unexpectedly: {exc}"


def generate_speech_audio(text: str, lang_code: str) -> Tuple[Optional[io.BytesIO], Optional[str]]:
    """Convert text to MP3 speech in memory using gTTS."""
    tts_code = resolve_tts_code(lang_code)
    if not tts_code:
        return None, "Text-to-Speech is not available for this target language."

    try:
        audio_buffer = io.BytesIO()
        tts = gTTS(text=text, lang=tts_code, slow=False)
        tts.write_to_fp(audio_buffer)
        audio_buffer.seek(0)
        return audio_buffer, None
    except Exception as exc:  # noqa: BLE001
        return None, f"Could not generate audio: {exc}"


# ---------------------------------------------------------------------------
# Theme & Styling (Dark Mode OFF = #171717, Light Mode ON)
# ---------------------------------------------------------------------------
def get_theme_tokens(light_mode: bool) -> Dict[str, str]:
    """Return exact colour tokens for Dark Mode (default) or Light Mode."""
    if light_mode:
        return {
            "bg": "#F4F1ED",
            "sidebar": "#EAE5DF",
            "card": "#FFFFFF",
            "input_bg": "#FAF8F5",
            "primary": "#D8C3AD",
            "secondary": "#A99A8C",
            "accent_hover": "#C5AE96",
            "accent_text": "#171717",
            "text": "#1A1A1A",
            "text_muted": "#6B6560",
            "border": "#D5CEC6",
            "header_grad": "linear-gradient(115deg, #EAE5DF 0%, #DFD7CE 52%, #A99A8C 100%)",
            "header_title": "#2A2520",
            "header_sub": "#4A443F",
            "btn_sec": "#EAE5DF",
            "btn_sec_hover": "#DDD6CE",
            "success_bg": "#E6F4EA",
            "success_border": "#B7DFC0",
            "success_text": "#1E5631",
        }
    return {
        "bg": "#171717",
        "sidebar": "#1C1C1C",
        "card": "#202020",
        "input_bg": "#1A1A1A",
        "primary": "#D8C3AD",
        "secondary": "#A99A8C",
        "accent_hover": "#C6B19B",
        "accent_text": "#171717",
        "text": "#F5F1EC",
        "text_muted": "#A7A29D",
        "border": "#414141",
        "header_grad": "linear-gradient(115deg, #202020 0%, #2A2622 54%, #5C5045 100%)",
        "header_title": "#D8C3AD",
        "header_sub": "#E6E0D8",
        "btn_sec": "#262626",
        "btn_sec_hover": "#303030",
        "success_bg": "#263A2B",
        "success_border": "#38553F",
        "success_text": "#B8E6A0",
    }


def inject_custom_css(light_mode: bool) -> None:
    """Inject CSS with fixed hero top clearance, centered swap, and charcoal/champagne palette."""
    t = get_theme_tokens(light_mode)
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        .stApp {{
            background-color: {t['bg']};
            color: {t['text']};
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }}

        html, body, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            color: {t['text']};
        }}

        /* Keep Streamlit top bar transparent & give generous top padding so hero is never clipped */
        header[data-testid="stHeader"] {{
            background: transparent !important;
        }}

        /* Lightweight Motion Keyframes */
        @keyframes lf-fade-up {{
            from {{
                opacity: 0;
                transform: translateY(8px);
            }}
            to {{
                opacity: 1;
                transform: translateY(0);
            }}
        }}
        @keyframes lf-spin-slow {{
            from {{ transform: rotate(0deg); }}
            to {{ transform: rotate(360deg); }}
        }}
        @keyframes lf-orbit-pulse {{
            0%, 100% {{ opacity: 0.45; transform: scale(1); }}
            50% {{ opacity: 0.95; transform: scale(1.25); }}
        }}
        @keyframes lf-check-pop {{
            0% {{ opacity: 0; transform: scale(0.7); }}
            70% {{ transform: scale(1.08); }}
            100% {{ opacity: 1; transform: scale(1); }}
        }}
        @keyframes lf-loading-bar {{
            0% {{ transform: translateX(-100%); }}
            100% {{ transform: translateX(250%); }}
        }}

        .block-container {{
            padding-top: 3.5rem !important;
            padding-bottom: 2.5rem !important;
            padding-left: 2rem !important;
            padding-right: 2rem !important;
            max-width: 1220px;
            margin-left: auto !important;
            margin-right: auto !important;
            transition: max-width 0.25s ease, padding 0.25s ease;
        }}

        /* ChatGPT-style Collapsible Sidebar */
        section[data-testid="stSidebar"] {{
            background-color: {t['sidebar']};
            border-right: 1px solid {t['border']};
            transition: min-width 0.25s ease, max-width 0.25s ease, width 0.25s ease, transform 0.25s ease !important;
        }}
        section[data-testid="stSidebar"][aria-expanded="true"] {{
            min-width: 300px !important;
            max-width: 300px !important;
        }}
        section[data-testid="stSidebar"][aria-expanded="false"] {{
            min-width: 0 !important;
            max-width: 0 !important;
            width: 0 !important;
            border-right: none !important;
            overflow: hidden !important;
        }}
        section[data-testid="stSidebar"][aria-expanded="false"] .sb-bottom-wave {{
            opacity: 0 !important;
            pointer-events: none !important;
        }}
        /* Style top-left Sidebar Toggle Button */
        div[data-testid="stSidebarCollapsedControl"] button,
        button[data-testid="stSidebarCollapseButton"],
        button[data-testid="stExpandSidebarButton"] {{
            background-color: {t['card']} !important;
            border: 1px solid {t['border']} !important;
            color: {t['primary']} !important;
            border-radius: 10px !important;
            transition: border-color 0.15s ease, background-color 0.15s ease, transform 0.15s ease !important;
        }}
        div[data-testid="stSidebarCollapsedControl"] button:hover,
        button[data-testid="stSidebarCollapseButton"]:hover,
        button[data-testid="stExpandSidebarButton"]:hover {{
            border-color: {t['primary']} !important;
            background-color: {t['btn_sec_hover']} !important;
        }}
        section[data-testid="stSidebar"] * {{
            color: {t['text']};
        }}
        .sb-brand-wrap {{
            display: flex;
            flex-direction: column;
            align-items: center;
            text-align: center;
            padding: 0.75rem 0 1rem 0;
            border-bottom: 1px solid {t['border']};
            margin-bottom: 1rem;
        }}
        .sb-globe {{
            color: {t['primary']} !important;
            margin-bottom: 0.5rem;
            display: flex;
            align-items: center;
            justify-content: center;
        }}
        .sb-globe svg {{
            stroke: {t['primary']} !important;
        }}
        .sb-title {{
            font-size: 1.35rem;
            font-weight: 700;
            color: {t['text']};
            margin: 0;
            letter-spacing: -0.02em;
        }}
        .sb-title-accent {{
            color: {t['primary']} !important;
        }}
        .sb-sub {{
            font-size: 0.7rem;
            color: {t['text_muted']};
            letter-spacing: 0.14em;
            text-transform: uppercase;
            margin-top: 0.2rem;
        }}

        /* Sidebar New Translation Button */
        section[data-testid="stSidebar"] div.stButton > button[kind="primary"],
        section[data-testid="stSidebar"] div.stButton > button[kind="primary"] p,
        section[data-testid="stSidebar"] div.stButton > button[kind="primary"] span,
        section[data-testid="stSidebar"] div.stButton > button[kind="primary"] svg {{
            background-color: {t['primary']} !important;
            color: #000000 !important;
            fill: #000000 !important;
        }}
        section[data-testid="stSidebar"] div.stButton > button[kind="primary"] {{
            border: 1px solid {t['secondary']} !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
        }}
        section[data-testid="stSidebar"] div.stButton > button[kind="primary"]:hover {{
            background-color: {t['accent_hover']} !important;
        }}
        section[data-testid="stSidebar"] > div:first-child {{
            padding-bottom: 120px;
            overflow-y: hidden !important;
            position: relative;
            z-index: 1;
        }}
        .sb-bottom-wave {{
            position: fixed;
            bottom: 0;
            left: 0;
            width: 300px;
            max-width: 100%;
            height: 110px;
            pointer-events: none;
            z-index: 0;
            opacity: 0.45;
        }}

        /* Hero Banner - fully visible, zero clipping */
        .lf-header {{
            background: {t['header_grad']};
            border: 1px solid {t['border']};
            border-radius: 16px;
            padding: 1.75rem 2.15rem;
            margin-top: 0.25rem;
            margin-bottom: 1.65rem;
            position: relative;
            overflow: hidden;
            box-sizing: border-box;
            width: 100%;
            animation: lf-fade-up 0.45s cubic-bezier(0.16, 1, 0.3, 1) both;
        }}
        .lf-header-content {{
            position: relative;
            z-index: 2;
            max-width: 72%;
        }}
        .lf-badge {{
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            background: rgba(216, 195, 173, 0.14);
            border: 1px solid {t['border']};
            color: {t['primary']};
            font-size: 0.68rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            margin-bottom: 0.75rem;
        }}
        .lf-title-row {{
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }}
        .lf-hero-icon {{
            color: {t['primary']};
            display: inline-flex;
            align-items: center;
        }}
        .lf-title {{
            margin: 0;
            font-size: 2.15rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: {t['text']};
            line-height: 1.15;
        }}
        .lf-title-accent {{
            color: {t['primary']} !important;
        }}
        .lf-subtitle {{
            margin: 0.45rem 0 0 0;
            font-size: 1rem;
            color: {t['header_sub']};
            font-weight: 400;
        }}
        .lf-tagline {{
            margin: 0.25rem 0 0 0;
            font-size: 0.82rem;
            color: {t['text_muted']};
            letter-spacing: 0.03em;
        }}
        .lf-world-svg {{
            position: absolute;
            right: 16px;
            top: 50%;
            transform: translateY(-50%);
            height: 155px;
            opacity: 0.38;
            pointer-events: none;
            z-index: 1;
        }}
        .lf-globe-spin {{
            transform-origin: 205px 100px;
            animation: lf-spin-slow 44s linear infinite;
        }}
        .lf-orbit-dot {{
            transform-box: fill-box;
            transform-origin: center;
            animation: lf-orbit-pulse 3.6s ease-in-out infinite;
        }}

        /* Workspace Cards - equal height & balanced */
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {t['card']};
            border: 1px solid {t['border']};
            border-radius: 14px;
            padding: 1.1rem 1.2rem;
            min-height: 490px;
            transition: border-color 0.25s ease, box-shadow 0.25s ease;
            animation: lf-fade-up 0.5s cubic-bezier(0.16, 1, 0.3, 1) 0.06s both;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"]:hover {{
            border-color: {t['secondary']};
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.22);
        }}

        .card-header-label {{
            font-size: 0.75rem;
            font-weight: 600;
            color: {t['text_muted']};
            text-transform: uppercase;
            letter-spacing: 0.06em;
            margin-bottom: 0.45rem;
        }}

        /* Dropdowns & Textarea */
        div[data-baseweb="select"] > div {{
            background-color: {t['card']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 10px !important;
            color: {t['text']} !important;
        }}
        div[data-baseweb="textarea"] textarea,
        textarea {{
            background-color: {t['input_bg']} !important;
            color: {t['text']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 10px !important;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
            font-size: 1rem !important;
            font-weight: 400 !important;
            line-height: 1.65 !important;
            padding: 0.95rem 1rem !important;
        }}
        div[data-baseweb="textarea"] textarea::placeholder,
        textarea::placeholder {{
            color: {t['text_muted']} !important;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
            font-size: 1rem !important;
            font-weight: 400 !important;
            line-height: 1.65 !important;
            font-style: italic !important;
            opacity: 1 !important;
        }}
        textarea:focus {{
            border-color: {t['primary']} !important;
            box-shadow: none !important;
        }}

        /* Counters */
        .stats-bar {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 0.8rem;
            color: {t['text_muted']};
            margin-top: -0.2rem;
            margin-bottom: 0.75rem;
        }}
        .stats-bar.limit-near {{
            color: {t['primary']};
            font-weight: 600;
        }}

        /* Success Banner & Champagne Loading Bar */
        .lf-success-banner {{
            background-color: {t['success_bg']};
            border: 1px solid {t['success_border']};
            color: {t['success_text']};
            border-radius: 10px;
            padding: 0.65rem 0.9rem;
            font-size: 0.9rem;
            font-weight: 500;
            display: flex;
            align-items: center;
            gap: 0.5rem;
            margin-bottom: 0.75rem;
            animation: lf-fade-up 0.3s ease both;
        }}
        .lf-success-banner svg {{
            animation: lf-check-pop 0.38s cubic-bezier(0.16, 1, 0.3, 1) both;
        }}
        .lf-loading-wrap {{
            background-color: {t['input_bg']};
            border: 1px solid {t['border']};
            border-radius: 10px;
            padding: 0.85rem 1rem;
            margin-bottom: 0.75rem;
        }}
        .lf-loading-label {{
            font-size: 0.85rem;
            color: {t['primary']};
            font-weight: 500;
            margin-bottom: 0.5rem;
        }}
        .lf-loading-track {{
            width: 100%;
            height: 4px;
            background: rgba(169, 154, 140, 0.18);
            border-radius: 999px;
            overflow: hidden;
        }}
        .lf-loading-fill {{
            width: 40%;
            height: 100%;
            background: linear-gradient(90deg, transparent, {t['primary']}, transparent);
            border-radius: 999px;
            animation: lf-loading-bar 1.1s ease-in-out infinite;
        }}

        /* Output Box */
        .output-box {{
            background-color: {t['input_bg']};
            border: 1px solid {t['border']};
            border-radius: 10px;
            padding: 0.95rem 1rem;
            height: 220px;
            overflow-y: auto;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
            font-size: 1rem !important;
            font-weight: 400 !important;
            line-height: 1.65 !important;
            color: {t['text']};
            white-space: pre-wrap;
            word-wrap: break-word;
            margin-bottom: 0.85rem;
            animation: lf-fade-up 0.32s ease both;
        }}
        .output-placeholder {{
            color: {t['text_muted']} !important;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
            font-size: 1rem !important;
            font-weight: 400 !important;
            line-height: 1.65 !important;
            font-style: italic !important;
        }}

        /* Primary Champagne-Beige Translate Button */
        div.stButton > button[kind="primary"] {{
            background-color: {t['primary']} !important;
            color: {t['accent_text']} !important;
            border: 1px solid {t['secondary']} !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
            font-size: 0.95rem !important;
            padding: 0.55rem 1.25rem !important;
            transition: transform 0.18s ease, box-shadow 0.2s ease, background-color 0.15s ease, opacity 0.15s ease !important;
        }}
        div.stButton > button[kind="primary"]:hover:not(:disabled) {{
            background-color: {t['accent_hover']} !important;
            transform: translateY(-1.5px);
            box-shadow: 0 4px 16px rgba(216, 195, 173, 0.25);
        }}
        div.stButton > button[kind="primary"]:disabled {{
            opacity: 0.45 !important;
            cursor: not-allowed !important;
        }}

        /* Secondary & Download Buttons */
        div.stButton > button[kind="secondary"],
        div.stDownloadButton > button {{
            background-color: {t['btn_sec']} !important;
            color: {t['text']} !important;
            border: 1px solid {t['border']} !important;
            border-radius: 10px !important;
            font-weight: 500 !important;
            transition: transform 0.18s ease, box-shadow 0.2s ease, background-color 0.15s ease, border-color 0.15s ease !important;
        }}
        div.stButton > button[kind="secondary"]:hover,
        div.stDownloadButton > button:hover {{
            background-color: {t['btn_sec_hover']} !important;
            border-color: {t['primary']} !important;
            transform: translateY(-1.5px);
            box-shadow: 0 4px 14px rgba(216, 195, 173, 0.16);
        }}

        /* Centered Circular Swap Button */
        div[data-testid="stHorizontalBlock"]:has(.swap-anchor) > div[data-testid="stColumn"]:nth-child(2) {{
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: flex-end !important;
        }}
        div[data-testid="stHorizontalBlock"]:has(.swap-anchor) > div[data-testid="stColumn"]:nth-child(2) div.stElementContainer {{
            display: flex !important;
            justify-content: center !important;
            width: 100% !important;
        }}
        div[data-testid="stHorizontalBlock"]:has(.swap-anchor) > div[data-testid="stColumn"]:nth-child(2) div.stButton {{
            display: flex !important;
            justify-content: center !important;
            width: 100% !important;
        }}
        div[data-testid="stHorizontalBlock"]:has(.swap-anchor) > div[data-testid="stColumn"]:nth-child(2) div.stButton > button {{
            width: 40px !important;
            height: 40px !important;
            min-width: 40px !important;
            border-radius: 999px !important;
            padding: 0 !important;
            margin: 0 auto 2px auto !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            background-color: {t['card']} !important;
            border: 1px solid {t['border']} !important;
            color: {t['primary']} !important;
            transition: transform 0.2s ease, border-color 0.15s ease, background-color 0.15s ease !important;
        }}
        div[data-testid="stHorizontalBlock"]:has(.swap-anchor) > div[data-testid="stColumn"]:nth-child(2) div.stButton > button:hover {{
            transform: rotate(180deg);
            border-color: {t['primary']} !important;
            background-color: {t['btn_sec_hover']} !important;
        }}

        /* Sidebar History & Favourite Cards + Internal Scroll */
        section[data-testid="stSidebar"] div[data-testid="stExpanderDetails"] {{
            max-height: 210px;
            overflow-y: auto;
            padding-right: 0.25rem;
        }}
        .sb-card {{
            background: {t['card']};
            border: 1px solid {t['border']};
            border-radius: 10px;
            padding: 0.6rem 0.75rem;
            margin-bottom: 0.5rem;
            font-size: 0.82rem;
        }}
        .sb-meta {{
            font-size: 0.73rem;
            font-weight: 600;
            color: {t['primary']};
            margin-bottom: 0.2rem;
        }}
        .sb-text {{
            color: {t['text_muted']};
            margin: 0;
            line-height: 1.4;
        }}

        /* Mobile Responsiveness */
        @media (max-width: 768px) {{
            .block-container {{
                padding-top: 3rem !important;
                padding-left: 1rem !important;
                padding-right: 1rem !important;
            }}
            .lf-header-content {{
                max-width: 100%;
            }}
            .lf-world-svg {{
                opacity: 0.14;
                height: 120px;
            }}
        }}

        /* Accessibility: Respect reduced motion preference */
        @media (prefers-reduced-motion: reduce) {{
            *, *::before, *::after {{
                animation-duration: 0.01ms !important;
                animation-iteration-count: 1 !important;
                transition-duration: 0.01ms !important;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Session State & Actions
# ---------------------------------------------------------------------------
def init_session_state(lang_names: List[str]) -> None:
    """Initialize all Streamlit session_state keys safely."""
    defaults = {
        "source_text": "",
        "translated_text": "",
        "source_lang": "English" if "English" in lang_names else AUTO_DETECT_LABEL,
        "target_lang": "Hindi" if "Hindi" in lang_names else lang_names[0],
        "history": [],
        "favourites": [],
        "audio_bytes": None,
        "last_error": None,
        "last_success": False,
        "light_mode": False,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def clear_text() -> None:
    """Reset active translation workspace."""
    st.session_state.source_text = ""
    st.session_state.translated_text = ""
    st.session_state.audio_bytes = None
    st.session_state.last_error = None
    st.session_state.last_success = False


def swap_languages() -> None:
    """Swap source and target languages, along with input/output text when available."""
    current_source = st.session_state.source_lang
    current_target = st.session_state.target_lang

    if current_source == AUTO_DETECT_LABEL:
        st.toast("Cannot swap when Source Language is set to Auto-Detect.")
        return

    st.session_state.source_lang = current_target
    st.session_state.target_lang = current_source

    if st.session_state.translated_text:
        st.session_state.source_text = st.session_state.translated_text
        st.session_state.translated_text = ""
        st.session_state.audio_bytes = None
        st.session_state.last_success = False


def toggle_favourite() -> None:
    """Save or remove the current translation from Favourite Translations."""
    src_txt = st.session_state.source_text.strip()
    tgt_txt = st.session_state.translated_text.strip()
    if not src_txt or not tgt_txt:
        return

    entry = {
        "source_lang": st.session_state.source_lang,
        "target_lang": st.session_state.target_lang,
        "source_text": src_txt,
        "translated_text": tgt_txt,
    }

    existing_idx = next(
        (
            i
            for i, fav in enumerate(st.session_state.favourites)
            if fav["source_text"] == src_txt
            and fav["translated_text"] == tgt_txt
            and fav["target_lang"] == entry["target_lang"]
        ),
        None,
    )
    if existing_idx is not None:
        st.session_state.favourites.pop(existing_idx)
        st.toast("Removed from Favourites.")
    else:
        st.session_state.favourites.insert(0, entry)
        st.toast("Saved to Favourite Translations.")


def is_current_favourite() -> bool:
    """Check if the current translation is already in favourites."""
    src_txt = st.session_state.source_text.strip()
    tgt_txt = st.session_state.translated_text.strip()
    return any(
        fav["source_text"] == src_txt
        and fav["translated_text"] == tgt_txt
        and fav["target_lang"] == st.session_state.target_lang
        for fav in st.session_state.favourites
    )


def render_copy_button(text_to_copy: str, light_mode: bool) -> None:
    """Render a theme-aware client-side Copy to Clipboard button with Lucide SVG."""
    t = get_theme_tokens(light_mode)
    safe_js_text = json.dumps(text_to_copy)
    components.html(
        f"""
        <style>
        body {{ margin: 0; background: transparent; }}
        .copy-btn {{
            width: 100%;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            background-color: {t['btn_sec']};
            color: {t['text']};
            border: 1px solid {t['border']};
            border-radius: 10px;
            padding: 8px 12px;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            font-size: 14px;
            font-weight: 500;
            cursor: pointer;
            transition: transform 0.18s ease, box-shadow 0.2s ease, background-color 0.15s ease, border-color 0.15s ease;
        }}
        .copy-btn:hover {{
            background-color: {t['btn_sec_hover']};
            border-color: {t['primary']};
            transform: translateY(-1.5px);
            box-shadow: 0 4px 14px rgba(216, 195, 173, 0.16);
        }}
        .copy-btn.copied {{
            background-color: {t['success_bg']};
            color: {t['success_text']};
            border-color: {t['success_border']};
        }}
        </style>
        <button id="copyBtn" class="copy-btn" onclick="copyText()">
            {SVG_COPY}
            <span id="copyLabel">Copy Translation</span>
        </button>
        <script>
        function copyText() {{
            const text = {safe_js_text};
            const btn = document.getElementById("copyBtn");
            const lbl = document.getElementById("copyLabel");
            if (navigator.clipboard && navigator.clipboard.writeText) {{
                navigator.clipboard.writeText(text).then(() => {{
                    lbl.innerText = "Copied";
                    btn.classList.add("copied");
                    setTimeout(() => {{
                        lbl.innerText = "Copy Translation";
                        btn.classList.remove("copied");
                    }}, 2000);
                }}).catch(() => fallbackCopy(text, btn, lbl));
            }} else {{
                fallbackCopy(text, btn, lbl);
            }}
        }}
        function fallbackCopy(text, btn, lbl) {{
            const ta = document.createElement("textarea");
            ta.value = text;
            ta.style.position = "fixed";
            ta.style.opacity = "0";
            document.body.appendChild(ta);
            ta.select();
            document.execCommand("copy");
            document.body.removeChild(ta);
            lbl.innerText = "Copied";
            btn.classList.add("copied");
            setTimeout(() => {{
                lbl.innerText = "Copy Translation";
                btn.classList.remove("copied");
            }}, 2000);
        }}
        </script>
        """,
        height=42,
    )


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
def render_sidebar() -> None:
    """Render minimalist 300px sidebar with SVG branding and vector icons."""
    with st.sidebar:
        st.markdown(
            f"""
            <div class="sb-brand-wrap">
                <div class="sb-globe">{SVG_GLOBE.format(size=42)}</div>
                <div class="sb-title">Lingua<span class="sb-title-accent">Flow</span></div>
                <div class="sb-sub">AI TRANSLATOR</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.button(
            "New Translation",
            icon=":material/add:",
            type="primary",
            use_container_width=True,
            on_click=clear_text,
        )

        st.write("")

        with st.expander(
            f"Translation History ({len(st.session_state.history)})",
            icon=":material/history:",
            expanded=True,
        ):
            if not st.session_state.history:
                st.caption("No translations yet in this session.")
            else:
                if st.button(
                    "Clear History",
                    key="clear_hist_btn",
                    icon=":material/delete_sweep:",
                    use_container_width=True,
                ):
                    st.session_state.history = []
                    st.rerun()
                for item in st.session_state.history[:8]:
                    src_p = html.escape(item["source_text"][:55])
                    tgt_p = html.escape(item["translated_text"][:55])
                    st.markdown(
                        f"""
                        <div class="sb-card">
                            <div class="sb-meta">{html.escape(item['source_lang'])} -> {html.escape(item['target_lang'])} | {item['time']}</div>
                            <p class="sb-text">In: {src_p}{'...' if len(item['source_text']) > 55 else ''}</p>
                            <p class="sb-text">Out: {tgt_p}{'...' if len(item['translated_text']) > 55 else ''}</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

        with st.expander(
            f"Favourite Translations ({len(st.session_state.favourites)})",
            icon=":material/star:",
            expanded=False,
        ):
            if not st.session_state.favourites:
                st.caption("Save translations using Favourite.")
            else:
                for idx, fav in enumerate(st.session_state.favourites):
                    src_p = html.escape(fav["source_text"][:50])
                    tgt_p = html.escape(fav["translated_text"][:50])
                    st.markdown(
                        f"""
                        <div class="sb-card">
                            <div class="sb-meta">{html.escape(fav['source_lang'])} -> {html.escape(fav['target_lang'])}</div>
                            <p class="sb-text">{src_p}{'...' if len(fav['source_text']) > 50 else ''}</p>
                            <p class="sb-text">{tgt_p}{'...' if len(fav['translated_text']) > 50 else ''}</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button("Load", key=f"load_fav_{idx}", use_container_width=True):
                        st.session_state.source_lang = fav["source_lang"]
                        st.session_state.target_lang = fav["target_lang"]
                        st.session_state.source_text = fav["source_text"]
                        st.session_state.translated_text = fav["translated_text"]
                        st.session_state.audio_bytes = None
                        st.rerun()

        with st.expander("About LinguaFlow", icon=":material/info:", expanded=False):
            st.markdown(
                """
                **LinguaFlow** supports **130+ languages** with auto-detection,
                Text-to-Speech (`gTTS`), session history, and favourites.
                """
            )

        st.write("")
        st.caption("LinguaFlow | 2027")
        st.markdown(
            """
            <div class="sb-bottom-wave">
                <svg viewBox="0 0 300 110" preserveAspectRatio="none" fill="none" xmlns="http://www.w3.org/2000/svg" style="width: 100%; height: 100%; display: block;">
                    <defs>
                        <linearGradient id="waveFade" x1="0" y1="0" x2="300" y2="0" gradientUnits="userSpaceOnUse">
                            <stop offset="0%" stop-color="#D8C3AD" stop-opacity="0.7"/>
                            <stop offset="50%" stop-color="#A99A8C" stop-opacity="0.65"/>
                            <stop offset="100%" stop-color="#D8C3AD" stop-opacity="0.35"/>
                        </linearGradient>
                    </defs>
                    <path d="M0 14 C75 20, 140 96, 300 42" stroke="url(#waveFade)" stroke-width="0.9"/>
                    <path d="M0 22 C78 28, 144 98, 300 49" stroke="url(#waveFade)" stroke-width="0.85"/>
                    <path d="M0 30 C81 36, 148 100, 300 56" stroke="url(#waveFade)" stroke-width="0.8"/>
                    <path d="M0 38 C84 44, 152 102, 300 63" stroke="url(#waveFade)" stroke-width="0.75"/>
                    <path d="M0 46 C87 52, 156 104, 300 70" stroke="url(#waveFade)" stroke-width="0.7"/>
                    <path d="M0 54 C90 60, 160 105, 300 77" stroke="url(#waveFade)" stroke-width="0.65"/>
                    <path d="M0 62 C93 68, 164 106, 300 84" stroke="url(#waveFade)" stroke-width="0.6"/>
                    <path d="M0 70 C96 76, 168 107, 300 91" stroke="url(#waveFade)" stroke-width="0.55"/>
                    <path d="M0 78 C99 84, 172 108, 300 98" stroke="url(#waveFade)" stroke-width="0.5"/>
                </svg>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# Main Application
# ---------------------------------------------------------------------------
def main() -> None:
    """Main Streamlit UI orchestration."""
    try:
        languages_map = get_supported_languages()
    except Exception as exc:  # noqa: BLE001
        st.error(
            f"Unable to load supported languages from Google Translate: {exc}. "
            "Please check your internet connection and refresh."
        )
        return

    lang_names = list(languages_map.keys())
    source_options = [AUTO_DETECT_LABEL] + lang_names

    init_session_state(lang_names)
    inject_custom_css(st.session_state.light_mode)
    render_sidebar()

    # Hero Section with full top clearance and decorative globe SVG
    st.markdown(
        f"""
        <div class="lf-header">
            <svg class="lf-world-svg" viewBox="0 0 320 200" fill="none" xmlns="http://www.w3.org/2000/svg">
                <g class="lf-globe-spin">
                    <circle cx="205" cy="100" r="88" stroke="#D8C3AD" stroke-width="1" stroke-dasharray="3 4"/>
                    <ellipse cx="205" cy="100" rx="48" ry="88" stroke="#D8C3AD" stroke-width="0.9" stroke-dasharray="2 4"/>
                    <ellipse cx="205" cy="100" rx="88" ry="34" stroke="#D8C3AD" stroke-width="0.9" stroke-dasharray="2 4"/>
                </g>
                <path d="M125 65 Q205 18 285 75" stroke="#D8C3AD" stroke-width="1.2" opacity="0.75"/>
                <circle class="lf-orbit-dot" cx="125" cy="65" r="3.5" fill="#D8C3AD"/>
                <circle class="lf-orbit-dot" cx="285" cy="75" r="3.5" fill="#D8C3AD" style="animation-delay: 1.5s;"/>
            </svg>
            <div class="lf-header-content">
                <div class="lf-badge">{SVG_SPARKLES}<span>AI LANGUAGE TRANSLATOR</span></div>
                <div class="lf-title-row">
                    <span class="lf-hero-icon">{SVG_GLOBE.format(size=34)}</span>
                    <h1 class="lf-title">Lingua<span class="lf-title-accent">Flow</span></h1>
                </div>
                <p class="lf-subtitle">Break Language Barriers.</p>
                <p class="lf-tagline">Translate. Connect. Communicate.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Centered 3-Column Language Selector Row
    sel_col1, swap_col, sel_col2 = st.columns([5, 1, 5], vertical_alignment="bottom")
    with sel_col1:
        st.selectbox("Source Language", options=source_options, key="source_lang")
    with swap_col:
        st.markdown('<span class="swap-anchor"></span>', unsafe_allow_html=True)
        st.button(
            "",
            icon=":material/swap_horiz:",
            help="Swap source and target languages",
            on_click=swap_languages,
        )
    with sel_col2:
        st.selectbox("Target Language", options=lang_names, key="target_lang")

    st.write("")

    # Side-by-Side Translation Cards
    left_col, right_col = st.columns(2, gap="large")

    with left_col:
        with st.container(border=True):
            st.markdown('<div class="card-header-label">SOURCE TEXT</div>', unsafe_allow_html=True)
            st.text_area(
                label="Source Text",
                label_visibility="collapsed",
                placeholder="Type or paste text here to translate...",
                height=220,
                max_chars=MAX_CHARS,
                key="source_text",
            )

            char_count = len(st.session_state.source_text)
            word_count = len(st.session_state.source_text.split()) if st.session_state.source_text.strip() else 0
            limit_cls = "stats-bar limit-near" if char_count >= MAX_CHARS * 0.9 else "stats-bar"
            st.markdown(
                f'<div class="{limit_cls}"><span>{word_count:,} words</span><span>{char_count:,} / {MAX_CHARS:,} characters</span></div>',
                unsafe_allow_html=True,
            )

            btn_tr_col, btn_clr_col = st.columns([2.2, 1])
            with btn_tr_col:
                translate_clicked = st.button(
                    "Translate",
                    icon=":material/auto_awesome:",
                    type="primary",
                    use_container_width=True,
                )
            with btn_clr_col:
                st.button(
                    "Clear",
                    icon=":material/delete:",
                    type="secondary",
                    on_click=clear_text,
                    use_container_width=True,
                )

            loading_slot = st.empty()

    if translate_clicked:
        src_label = st.session_state.source_lang
        tgt_label = st.session_state.target_lang
        src_code = "auto" if src_label == AUTO_DETECT_LABEL else languages_map[src_label]
        tgt_code = languages_map[tgt_label]

        loading_slot.markdown(
            f"""
            <div class="lf-loading-wrap" style="margin-top: 0.5rem; margin-bottom: 0.5rem; padding: 0.65rem 0.9rem;">
                <div class="lf-loading-label">Translating to {html.escape(tgt_label)}...</div>
                <div class="lf-loading-track"><div class="lf-loading-fill"></div></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        translated, error = translate_text(st.session_state.source_text, src_code, tgt_code)
        loading_slot.empty()

        if error:
            st.session_state.last_error = error
            st.session_state.last_success = False
            st.session_state.translated_text = ""
            st.session_state.audio_bytes = None
        else:
            st.session_state.last_error = None
            st.session_state.last_success = True
            st.session_state.translated_text = translated
            st.session_state.audio_bytes = None
            st.session_state.history.insert(
                0,
                {
                    "source_lang": src_label,
                    "target_lang": tgt_label,
                    "source_text": st.session_state.source_text.strip(),
                    "translated_text": translated,
                    "time": datetime.now().strftime("%H:%M:%S"),
                },
            )

    with right_col:
        with st.container(border=True):
            st.markdown(
                f'<div class="card-header-label">TRANSLATED TEXT ({html.escape(st.session_state.target_lang).upper()})</div>',
                unsafe_allow_html=True,
            )

            if st.session_state.last_error:
                st.error(st.session_state.last_error, icon=":material/warning:")
            elif st.session_state.last_success and st.session_state.translated_text:
                st.markdown(
                    f'<div class="lf-success-banner">{SVG_CHECK_CIRCLE}<span>Translated to {html.escape(st.session_state.target_lang)}</span></div>',
                    unsafe_allow_html=True,
                )

            if st.session_state.translated_text:
                safe_output = html.escape(st.session_state.translated_text)
                st.markdown(f'<div class="output-box">{safe_output}</div>', unsafe_allow_html=True)

                act1, act2 = st.columns(2)
                with act1:
                    render_copy_button(st.session_state.translated_text, st.session_state.light_mode)
                with act2:
                    if st.button(
                        "Listen (TTS)",
                        icon=":material/volume_up:",
                        use_container_width=True,
                    ):
                        tgt_code = languages_map[st.session_state.target_lang]
                        with st.spinner("Generating audio..."):
                            audio_buf, tts_err = generate_speech_audio(
                                st.session_state.translated_text,
                                tgt_code,
                            )
                        if tts_err:
                            st.info(tts_err, icon=":material/info:")
                        else:
                            st.session_state.audio_bytes = audio_buf.getvalue()

                act3, act4 = st.columns(2)
                with act3:
                    st.download_button(
                        label="Download TXT",
                        icon=":material/download:",
                        data=st.session_state.translated_text.encode("utf-8"),
                        file_name=f"translation_{st.session_state.target_lang.lower()}.txt",
                        mime="text/plain",
                        use_container_width=True,
                    )
                with act4:
                    fav_label = "Saved" if is_current_favourite() else "Favourite"
                    fav_icon = ":material/star:" if is_current_favourite() else ":material/star_border:"
                    st.button(
                        fav_label,
                        icon=fav_icon,
                        key="fav_toggle_btn",
                        on_click=toggle_favourite,
                        use_container_width=True,
                    )

                if st.session_state.audio_bytes:
                    st.audio(st.session_state.audio_bytes, format="audio/mp3")
            else:
                st.markdown(
                    '<div class="output-box"><span class="output-placeholder">Your translated text will appear here...</span></div>',
                    unsafe_allow_html=True,
                )


if __name__ == "__main__":
    main()
