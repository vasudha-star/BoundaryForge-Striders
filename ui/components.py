"""Shared Aurora UI components for BoundaryForge."""
import streamlit as st
from .theme import LOGO_SVG, esc, get_tokens, render_html


def render_app_header(mode: str, context_repo: str, latest_run_label: str, env_status: str) -> None:
    t = get_tokens(mode)
    render_html(
        f"""
        <div class="bf-shell-header">
        <div class="bf-brand-wrap">
        {LOGO_SVG}
        <div>
        <div class="bf-brand-title">BoundaryForge <span style="font-weight:500;color:{t['text_muted']};font-size:0.88rem;">· AI Evaluation Studio</span></div>
        <div class="bf-brand-sub">Generate with Precision. Evaluate with Evidence.</div>
        </div>
        </div>
        <div class="bf-context-row">
        <span class="bf-pill bf-pill-violet">Repository: {esc(context_repo)}</span>
        <span class="bf-pill bf-pill-info">{esc(latest_run_label)}</span>
        <span class="bf-pill bf-pill-success">{esc(env_status)}</span>
        <span class="bf-pill bf-pill-info">v2.0</span>
        </div>
        </div>
        """
    )


def render_page_intro(title: str, subtitle: str, breadcrumb: str | None = None) -> None:
    if breadcrumb:
        st.caption(breadcrumb)
    st.markdown(f"## {esc(title)}")
    render_html(f"<p style='margin-top:-6px;margin-bottom:18px;font-size:0.98rem;opacity:0.85;'>{esc(subtitle)}</p>")


def render_kpi_card(mode: str, icon_text: str, value: str, label: str, caption: str, accent_bg: str | None = None, accent_fg: str | None = None) -> None:
    t = get_tokens(mode)
    bg = accent_bg or t["soft_lavender"]
    fg = accent_fg or t["deep_violet"]
    render_html(
        f"""
        <div class="bf-kpi-card">
        <div class="bf-kpi-icon" style="background:{bg};color:{fg};">{esc(icon_text)}</div>
        <div class="bf-kpi-value">{esc(value)}</div>
        <div class="bf-kpi-label">{esc(label)}</div>
        <div class="bf-kpi-caption">{esc(caption)}</div>
        </div>
        """
    )


def status_pill(text: str, kind: str = "violet") -> str:
    cls = {
        "success": "bf-pill-success",
        "failure": "bf-pill-failure",
        "warning": "bf-pill-warning",
        "info": "bf-pill-info",
        "violet": "bf-pill-violet",
    }.get(kind, "bf-pill-violet")
    return f'<span class="bf-pill {cls}">{esc(text)}</span>'


def render_callout(mode: str, title: str, body: str, kind: str = "info") -> None:
    t = get_tokens(mode)
    bg_map = {
        "success": t["success_bg"],
        "failure": t["failure_bg"],
        "warning": t["warning_bg"],
        "violet": t["soft_lavender"],
        "info": t["info_bg"],
    }
    fg_map = {
        "success": t["success"],
        "failure": t["failure"],
        "warning": t["warning"],
        "violet": t["deep_violet"],
        "info": t["text_primary"],
    }
    render_html(
        f"""
        <div class="bf-pastel-panel" style="background:{bg_map.get(kind, t['info_bg'])};">
        <div style="font-weight:700;font-size:0.95rem;color:{fg_map.get(kind, t['text_primary'])};margin-bottom:4px;">{esc(title)}</div>
        <div style="font-size:0.9rem;color:{t['text_secondary']};line-height:1.55;">{esc(body)}</div>
        </div>
        """
    )


def render_pipeline_strip(mode: str) -> None:
    stages = [
        ("1. Discovery", "Verify repository baseline and discover compatible public capabilities.", False),
        ("2. BTG Rules", "Behavioral Transformation Grammar selects typed behavioral extensions.", True),
        ("3. Independent Oracle", "Compile requirements and expected behavior before patch synthesis.", True),
        ("4. Witnesses", "Generate Change, Preservation, Interaction, and lazy stream checks.", False),
        ("5. Synthesis", "Compile reference, valid alternative, and semantic defect variants.", False),
        ("6. Validation", "Execute native regression tests and isolated oracle checks.", False),
        ("7. Task Gate", "Publish immutable task package only when all 11 gates pass.", False),
    ]
    cols = st.columns(len(stages))
    for col, (title, desc, highlight) in zip(cols, stages):
        cls = "bf-stage-card bf-stage-btg" if highlight else "bf-stage-card"
        with col:
            render_html(
                f"""
                <div class="{cls}">
                <div class="bf-stage-title">{esc(title)}</div>
                <div class="bf-stage-desc">{esc(desc)}</div>
                </div>
                """
            )


def render_value_chips(items: list[str]) -> None:
    if not items:
        st.caption("Empty collection")
        return
    chips = "".join(f'<span class="bf-chip">{esc(item)}</span>' for item in items[:24])
    extra = f'<span class="bf-chip">+{len(items) - 24} more</span>' if len(items) > 24 else ""
    render_html(f'<div style="margin:6px 0;">{chips}{extra}</div>')
