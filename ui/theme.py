"""Aurora visual design system: centralized tokens, brand SVG, and safe HTML rendering."""
import html
import streamlit as st

AURORA_LIGHT = {
    "name": "Aurora Light",
    "bg_main": "#F5F3FC",
    "bg_sidebar": "#FDFCFF",
    "bg_card": "#FFFFFF",
    "primary": "#7950D9",
    "primary_hover": "#6941C6",
    "secondary": "#AD8CF4",
    "deep_violet": "#4C328D",
    "soft_lavender": "#EDE2FF",
    "pastel_blue": "#E4EAFE",
    "pastel_pink": "#FCE7F3",
    "text_primary": "#27213C",
    "text_secondary": "#625B75",
    "text_muted": "#807791",
    "border": "#E8E1F3",
    "success": "#168B76",
    "success_bg": "#E5F6EF",
    "failure": "#E06478",
    "failure_bg": "#FDECF0",
    "warning": "#B7791F",
    "warning_bg": "#FFF4DC",
    "info_bg": "#E9EEFF",
    "hero_gradient": "linear-gradient(120deg, #EDE2FF 0%, #E4EAFE 55%, #FCE7F3 100%)",
    "btn_gradient": "linear-gradient(110deg, #7950D9 0%, #9670E8 100%)",
    "shadow": "0 4px 20px rgba(76, 50, 141, 0.055)",
    "chart_bg": "#FFFFFF",
    "chart_grid": "#EFEAF8",
}

MIDNIGHT_AURORA = {
    "name": "Midnight Aurora",
    "bg_main": "#181326",
    "bg_sidebar": "#1F1833",
    "bg_card": "#261E3D",
    "primary": "#9F7AEA",
    "primary_hover": "#B794F4",
    "secondary": "#C4B5FD",
    "deep_violet": "#EDE9FE",
    "soft_lavender": "#342854",
    "pastel_blue": "#272E4F",
    "pastel_pink": "#3B2242",
    "text_primary": "#F5F3FF",
    "text_secondary": "#D6CEE8",
    "text_muted": "#A99EC4",
    "border": "#3A2F5B",
    "success": "#34D399",
    "success_bg": "#153830",
    "failure": "#FB7185",
    "failure_bg": "#3D1D28",
    "warning": "#FBBF24",
    "warning_bg": "#3A2D16",
    "info_bg": "#232B4C",
    "hero_gradient": "linear-gradient(120deg, #2D214C 0%, #242B52 55%, #3B2044 100%)",
    "btn_gradient": "linear-gradient(110deg, #7950D9 0%, #9670E8 100%)",
    "shadow": "0 6px 24px rgba(8, 5, 18, 0.35)",
    "chart_bg": "#261E3D",
    "chart_grid": "#382E57",
}

CHART_PALETTE = {
    "BoundaryForge": "#7950D9",
    "Feature-focused": "#A78BFA",
    "Unstructured": "#8EA5DF",
    "Mixed sampling": "#E8A0B5",
    "Native regression only": "#B8BEC9",
}

# Single-line SVGs prevent CommonMark from misinterpreting indented markup as code blocks.
LOGO_SVG = (
    '<svg width="38" height="38" viewBox="0 0 38 38" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="BoundaryForge logo">'
    '<rect x="2" y="2" width="34" height="34" rx="10" fill="#EDE2FF" stroke="#7950D9" stroke-width="1.75"/>'
    '<path d="M11 13H21.5C23.433 13 25 14.567 25 16.5C25 18.433 23.433 20 21.5 20H11V13Z" stroke="#4C328D" stroke-width="1.8" stroke-linejoin="round"/>'
    '<path d="M11 20H23C25.2091 20 27 21.7909 27 24C27 26.2091 25.2091 28 23 28H11V20Z" stroke="#7950D9" stroke-width="1.8" stroke-linejoin="round"/>'
    '<circle cx="27" cy="11" r="2.75" fill="#168B76"/>'
    '</svg>'
)

NAV_ICONS = {
    "Overview": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>',
    "Repository Explorer": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 7a2 2 0 0 1 2-2h5l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z"/></svg>',
    "Task Factory": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3l1.8 4.2L18 9l-4.2 1.8L12 15l-1.8-4.2L6 9l4.2-1.8L12 3z"/><path d="M5 19l1-2.5L8.5 15 6 14l-1-2.5L4 14l-2.5 1L4 16.5 5 19z"/></svg>',
    "Oracle Studio": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M9.5 12l2 2 3.5-4"/></svg>',
    "Validation Lab": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 3h6"/><path d="M10 3v5l-4.5 7.5A2 2 0 0 0 7.2 18.5h9.6a2 2 0 0 0 1.7-3L14 8V3"/></svg>',
    "Research Analytics": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19h16"/><rect x="6" y="10" width="3" height="6" rx="1"/><rect x="11" y="6" width="3" height="10" rx="1"/><rect x="16" y="12" width="3" height="4" rx="1"/></svg>',
    "Task Library": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>',
}


def get_tokens(mode: str = "Aurora Light") -> dict:
    return MIDNIGHT_AURORA if mode == "Midnight Aurora" else AURORA_LIGHT


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def render_html(markup: str) -> None:
    """Render HTML cleanly without triggering CommonMark 4-space indented code blocks."""
    cleaned = "\n".join(line.lstrip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def inject_css(mode: str = "Aurora Light") -> None:
    t = get_tokens(mode)
    render_html(
        f"""
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet">
        <style>
        html, body, .stApp, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            -webkit-font-smoothing: antialiased;
        }}
        .stApp {{
            background-color: {t["bg_main"]};
            color: {t["text_primary"]};
        }}
        section[data-testid="stSidebar"] {{
            background-color: {t["bg_sidebar"]};
            border-right: 1px solid {t["border"]};
        }}
        section[data-testid="stSidebar"] .stButton > button {{
            background: transparent;
            border: 1px solid transparent;
            color: {t["text_secondary"]};
            border-radius: 10px;
            font-weight: 500;
            font-size: 0.9rem;
            padding: 0.48rem 0.78rem;
            text-align: left;
            justify-content: flex-start;
            transition: all 0.15s ease;
        }}
        section[data-testid="stSidebar"] .stButton > button:hover {{
            background: {t["soft_lavender"]};
            color: {t["deep_violet"]};
            border-color: {t["border"]};
        }}
        .block-container {{
            padding-top: 1.35rem;
            padding-bottom: 3rem;
            max-width: 1280px;
        }}
        h1, h2, h3, .bf-brand-title, .bf-kpi-value {{
            font-family: 'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            color: {t["text_primary"]};
            letter-spacing: -0.02em;
        }}
        .bf-shell-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 12px;
            background: {t["bg_card"]};
            border: 1px solid {t["border"]};
            border-radius: 16px;
            padding: 14px 22px;
            margin-bottom: 20px;
            box-shadow: {t["shadow"]};
        }}
        .bf-brand-wrap {{
            display: flex;
            align-items: center;
            gap: 14px;
        }}
        .bf-brand-title {{
            font-size: 1.18rem;
            font-weight: 800;
            color: {t["text_primary"]};
            line-height: 1.15;
        }}
        .bf-brand-sub {{
            font-size: 0.82rem;
            color: {t["text_muted"]};
            font-weight: 500;
            margin-top: 2px;
        }}
        .bf-context-row {{
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 8px;
        }}
        .bf-hero {{
            background: {t["hero_gradient"]};
            border: 1px solid {t["border"]};
            border-radius: 18px;
            padding: 30px 34px;
            margin-bottom: 18px;
            box-shadow: {t["shadow"]};
        }}
        .bf-hero-eyebrow {{
            display: inline-block;
            background: {t["bg_card"]};
            color: {t["deep_violet"]};
            border: 1px solid {t["border"]};
            padding: 4px 12px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            margin-bottom: 12px;
        }}
        .bf-hero h1 {{
            margin: 0;
            font-size: 2.2rem;
            font-weight: 800;
            color: {t["text_primary"]};
            line-height: 1.15;
        }}
        .bf-hero p {{
            margin: 12px 0 0;
            font-size: 1.02rem;
            color: {t["text_secondary"]};
            max-width: 760px;
            line-height: 1.6;
        }}
        .bf-card {{
            background: {t["bg_card"]};
            border: 1px solid {t["border"]};
            border-radius: 16px;
            padding: 18px 20px;
            box-shadow: {t["shadow"]};
            height: 100%;
        }}
        .bf-kpi-card {{
            background: {t["bg_card"]};
            border: 1px solid {t["border"]};
            border-radius: 16px;
            padding: 16px 18px;
            box-shadow: {t["shadow"]};
            min-height: 132px;
        }}
        .bf-kpi-icon {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 34px;
            height: 34px;
            border-radius: 10px;
            font-size: 0.85rem;
            font-weight: 700;
            margin-bottom: 10px;
        }}
        .bf-kpi-value {{
            font-size: 1.8rem;
            font-weight: 800;
            font-variant-numeric: tabular-nums;
            color: {t["text_primary"]};
            line-height: 1.1;
        }}
        .bf-kpi-label {{
            font-size: 0.85rem;
            font-weight: 600;
            color: {t["text_secondary"]};
            margin-top: 5px;
        }}
        .bf-kpi-caption {{
            font-size: 0.76rem;
            color: {t["text_muted"]};
            margin-top: 4px;
        }}
        .bf-pill {{
            display: inline-block;
            padding: 4px 11px;
            border-radius: 999px;
            font-size: 0.77rem;
            font-weight: 600;
            line-height: 1.35;
        }}
        .bf-pill-success {{ background: {t["success_bg"]}; color: {t["success"]}; }}
        .bf-pill-failure {{ background: {t["failure_bg"]}; color: {t["failure"]}; }}
        .bf-pill-warning {{ background: {t["warning_bg"]}; color: {t["warning"]}; }}
        .bf-pill-violet {{ background: {t["soft_lavender"]}; color: {t["deep_violet"]}; }}
        .bf-pill-info {{ background: {t["info_bg"]}; color: {t["text_secondary"]}; }}
        .bf-stage-card {{
            background: {t["bg_card"]};
            border: 1px solid {t["border"]};
            border-radius: 14px;
            padding: 13px 14px;
            min-height: 104px;
            box-shadow: {t["shadow"]};
        }}
        .bf-stage-btg {{
            background: {t["soft_lavender"]};
            border: 1.5px solid {t["primary"]};
        }}
        .bf-stage-title {{
            font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
            font-size: 0.85rem;
            font-weight: 700;
            color: {t["text_primary"]};
            margin-bottom: 5px;
        }}
        .bf-stage-desc {{
            font-size: 0.76rem;
            color: {t["text_secondary"]};
            line-height: 1.4;
        }}
        .bf-pastel-panel {{
            border-radius: 16px;
            padding: 18px 20px;
            border: 1px solid {t["border"]};
            margin-bottom: 12px;
        }}
        .bf-chip {{
            display: inline-block;
            background: {t["bg_card"]};
            border: 1px solid {t["border"]};
            color: {t["text_primary"]};
            border-radius: 8px;
            padding: 4px 10px;
            margin: 3px 4px 3px 0;
            font-size: 0.82rem;
            font-weight: 500;
        }}
        .stButton > button[kind="primary"] {{
            background: {t["btn_gradient"]};
            color: #FFFFFF;
            border: none;
            border-radius: 10px;
            font-weight: 600;
            padding: 0.52rem 1.2rem;
            box-shadow: 0 3px 12px rgba(121, 80, 217, 0.22);
        }}
        .stButton > button[kind="primary"]:hover {{
            background: {t["primary_hover"]};
            color: #FFFFFF;
        }}
        .stButton > button[kind="secondary"] {{
            background: {t["bg_card"]};
            color: {t["deep_violet"]};
            border: 1px solid {t["border"]};
            border-radius: 10px;
            font-weight: 600;
        }}
        </style>
        """
    )
