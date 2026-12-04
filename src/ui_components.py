"""Komponen UI & gaya CSS kustom untuk Sistem Manajemen Risiko Terintegrasi ISO 31000."""

from __future__ import annotations

import html
import streamlit as st

from src.iso_standards import ISO_STANDARDS_CATALOG, classify_risk_score


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
        }
        .erm-hero {
            background: linear-gradient(120deg, #0f4c81 0%, #1e3a5f 55%, #0369a1 100%);
            color: #ffffff;
            padding: 1.25rem 1.5rem;
            border-radius: 12px;
            margin-bottom: 1.15rem;
            box-shadow: 0 4px 14px rgba(15, 76, 129, 0.16);
        }
        .erm-hero h1 {
            color: #ffffff !important;
            font-size: 1.55rem !important;
            margin: 0 0 0.25rem 0 !important;
            font-weight: 800;
        }
        .erm-hero p {
            color: #e0f2fe !important;
            margin: 0;
            font-size: 0.92rem;
        }
        .kpi-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-top: 4px solid #0f4c81;
            border-radius: 10px;
            padding: 0.9rem 1rem;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.05);
            height: 100%;
        }
        .kpi-label {
            font-size: 0.76rem;
            font-weight: 700;
            color: #475569;
            text-transform: uppercase;
            letter-spacing: 0.45px;
        }
        .kpi-value {
            font-size: 1.65rem;
            font-weight: 800;
            color: #0f172a;
            margin-top: 0.25rem;
            line-height: 1.15;
        }
        .kpi-sub {
            font-size: 0.78rem;
            color: #64748b;
            margin-top: 0.3rem;
        }
        .badge-pill {
            display: inline-block;
            padding: 0.18rem 0.62rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 700;
            margin-right: 0.25rem;
            margin-bottom: 0.2rem;
        }
        .clause-banner {
            background: #f0f7ff;
            border-left: 4px solid #0f4c81;
            padding: 0.7rem 1rem;
            border-radius: 0 8px 8px 0;
            margin-bottom: 1rem;
            font-size: 0.88rem;
            color: #1e293b;
        }
        .narrative-box {
            background: #f8fafc;
            border: 1px solid #cbd5e1;
            border-left: 4px solid #0f4c81;
            border-radius: 0 10px 10px 0;
            padding: 1rem 1.25rem;
            margin-top: 0.65rem;
            margin-bottom: 1rem;
            font-size: 0.91rem;
            line-height: 1.65;
            color: #1e293b;
            text-align: justify;
        }
        .risk-detail-box {
            background: #f8fafc;
            border: 1px solid #cbd5e1;
            border-radius: 10px;
            padding: 1rem 1.15rem;
            margin-top: 0.5rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero_header(title: str, subtitle: str, badge_text: str = "ISO 31000:2018 • IMS Terintegrasi") -> None:
    st.markdown(
        f"""
        <div class="erm-hero">
            <div style="font-size:0.75rem;text-transform:uppercase;letter-spacing:0.8px;color:#bae6fd;font-weight:700;margin-bottom:4px;">
                {html.escape(badge_text)}
            </div>
            <h1>{html.escape(title)}</h1>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, subtext: str, accent_color: str = "#0f4c81") -> None:
    st.markdown(
        f"""
        <div class="kpi-card" style="border-top-color:{accent_color};">
            <div class="kpi-label">{html.escape(label)}</div>
            <div class="kpi-value" style="color:{accent_color};">{html.escape(value)}</div>
            <div class="kpi-sub">{html.escape(subtext)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_clause_banner(clause_ref: str, summary: str) -> None:
    st.markdown(
        f"""
        <div class="clause-banner">
            <strong>Acuan {html.escape(clause_ref)}</strong> — {html.escape(summary)}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_narrative_box(title: str, paragraphs: list[str]) -> None:
    p_html = "".join(f"<p style='margin:0 0 0.65rem 0;'>{html.escape(p)}</p>" for p in paragraphs)
    st.markdown(
        f"""
        <div class="narrative-box">
            <div style="font-weight:800;color:#0f4c81;font-size:0.95rem;margin-bottom:0.5rem;letter-spacing:0.2px;">
                {html.escape(title)}
            </div>
            {p_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def risk_level_badge_html(score: int) -> str:
    meta = classify_risk_score(score)
    return (
        f'<span class="badge-pill" style="background:{meta.bg_color};color:{meta.text_color};'
        f'border:1px solid {meta.color};">{score} — {meta.level}</span>'
    )


def appetite_badge_html(status: str) -> str:
    if status == "Melebihi Toleransi":
        bg, fg, bd = "#fee2e2", "#991b1b", "#dc2626"
    elif status == "Melebihi Appetite":
        bg, fg, bd = "#ffedd5", "#9a3412", "#ea580c"
    else:
        bg, fg, bd = "#dcfce7", "#166534", "#16a34a"
    return f'<span class="badge-pill" style="background:{bg};color:{fg};border:1px solid {bd};">{html.escape(status)}</span>'


def kri_badge_html(status: str) -> str:
    if "Merah" in status:
        bg, fg, bd = "#fee2e2", "#991b1b", "#dc2626"
    elif "Kuning" in status:
        bg, fg, bd = "#fef9c3", "#854d0e", "#ca8a04"
    else:
        bg, fg, bd = "#dcfce7", "#166534", "#16a34a"
    return f'<span class="badge-pill" style="background:{bg};color:{fg};border:1px solid {bd};">{html.escape(status)}</span>'


def iso_chips_html(iso_standards_str: str) -> str:
    chips = []
    for std_name, meta in ISO_STANDARDS_CATALOG.items():
        if std_name in str(iso_standards_str):
            chips.append(
                f'<span class="badge-pill" style="background:{meta["color"]}18;color:{meta["color"]};'
                f'border:1px solid {meta["color"]}66;">{meta["short_name"]}</span>'
            )
    return "".join(chips) if chips else '<span class="badge-pill" style="background:#e2e8f0;color:#334155;">ISO 31000</span>'
