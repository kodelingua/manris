"""Modul visualisasi analitik ISO 31000:2018, ISO/IEC 31010, dan IMS berbasis Plotly."""

from __future__ import annotations

import math
from typing import Dict, List

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.iso_standards import IMPACT_SCALE, ISO_STANDARDS_CATALOG, LIKELIHOOD_SCALE, classify_risk_score
from src.text_style import fmt_desimal, fmt_rupiah_juta

DEFAULT_SOURCE_NOTE = "Sumber: Sistem Manajemen Risiko Terintegrasi (ISO 31000:2018 & IMS), 2026"


def _add_source_footer(fig: go.Figure, source_text: str = DEFAULT_SOURCE_NOTE) -> None:
    fig.add_annotation(
        x=0,
        y=-0.16,
        xref="paper",
        yref="paper",
        text=f"<i>{source_text}</i>",
        showarrow=False,
        xanchor="left",
        font=dict(size=10, color="#64748b"),
    )


def _cell_zone_value(score: int) -> int:
    if score <= 4:
        return 1  # Rendah
    if score <= 9:
        return 2  # Sedang
    if score <= 15:
        return 3  # Tinggi
    return 4  # Ekstrem


def build_risk_matrix_5x5(
    risks_df: pd.DataFrame,
    mode: str = "residual",
    title: str = "Peta Risiko 5×5 (Residual Risk)",
) -> go.Figure:
    """Membuat matriks risiko 5×5 ISO 31000 interaktif dengan plot titik risiko & label kode."""
    l_col = f"{mode}_l"
    i_col = f"{mode}_i"
    s_col = f"{mode}_score"
    lvl_col = f"{mode}_level"

    z_zones = np.zeros((5, 5), dtype=int)
    text_scores = []
    for l_idx in range(1, 6):
        row_txt = []
        for i_idx in range(1, 6):
            sc = l_idx * i_idx
            z_zones[l_idx - 1, i_idx - 1] = _cell_zone_value(sc)
            row_txt.append(f"{sc}")
        text_scores.append(row_txt)

    # Colorscale diskret untuk 4 zona (1=Hijau, 2=Kuning, 3=Oranye, 4=Merah)
    colorscale = [
        [0.00, "#dcfce7"], [0.25, "#dcfce7"],
        [0.25, "#fef9c3"], [0.50, "#fef9c3"],
        [0.50, "#fed7aa"], [0.75, "#fed7aa"],
        [0.75, "#fecaca"], [1.00, "#fecaca"],
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Heatmap(
            x=[1, 2, 3, 4, 5],
            y=[1, 2, 3, 4, 5],
            z=z_zones,
            zmin=0.5,
            zmax=4.5,
            colorscale=colorscale,
            showscale=False,
            hoverinfo="skip",
            xgap=4,
            ygap=4,
        )
    )

    # Anotasi skor di sudut setiap sel
    for l_idx in range(1, 6):
        for i_idx in range(1, 6):
            sc = l_idx * i_idx
            fig.add_annotation(
                x=i_idx + 0.36,
                y=l_idx - 0.36,
                text=f"<b>{sc}</b>",
                showarrow=False,
                font=dict(size=10, color="#64748b"),
            )

    if not risks_df.empty:
        # Kelompokkan risiko yang menempati sel (I, L) yang sama agar tidak saling menumpuk
        grouped: Dict[tuple, List[pd.Series]] = {}
        for _, row in risks_df.iterrows():
            key = (int(row[i_col]), int(row[l_col]))
            grouped.setdefault(key, []).append(row)

        xs, ys, labels, hovers, marker_colors, border_colors = [], [], [], [], [], []
        for (imp, lik), items in grouped.items():
            n = len(items)
            for idx, row in enumerate(items):
                if n == 1:
                    dx, dy = 0.0, 0.0
                else:
                    angle = (2 * math.pi * idx) / n + math.pi / 4
                    radius = 0.19 if n <= 4 else 0.24
                    dx = radius * math.cos(angle)
                    dy = radius * math.sin(angle)
                xs.append(imp + dx)
                ys.append(lik + dy)
                short_code = str(row["risk_code"]).replace("RSK-", "")
                labels.append(short_code)
                breach_flag = row.get("appetite_status", "Dalam Appetite") != "Dalam Appetite"
                marker_colors.append("#0f4c81" if not breach_flag else "#991b1b")
                border_colors.append("#ffffff")
                hovers.append(
                    f"<b>{row['risk_code']}</b> — {row['title']}<br>"
                    f"Kategori: {row['category']} | Unit: {row['business_unit']}<br>"
                    f"Skor ({mode.title()}): <b>L{row[l_col]} × I{row[i_col]} = {row[s_col]} ({row[lvl_col]})</b><br>"
                    f"Status Appetite: <b>{row.get('appetite_status', '-')}</b> (Maks: {row.get('appetite_max', '-')})<br>"
                    f"Standar ISO: {row['iso_standards']}<br>"
                    f"Estimasi Eksposur: {fmt_rupiah_juta(row['financial_exposure_idr'])}"
                )

        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="markers+text",
                text=labels,
                textposition="top center",
                textfont=dict(size=9.5, color="#0f172a", family="Arial Black"),
                marker=dict(
                    size=16,
                    color=marker_colors,
                    line=dict(width=2, color=border_colors),
                    symbol="circle",
                ),
                hovertemplate="%{customdata}<extra></extra>",
                customdata=hovers,
                name="Risiko",
            )
        )

    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color="#0f172a")),
        xaxis=dict(
            title="<b>Dampak (Impact / Consequence)</b>",
            tickmode="array",
            tickvals=[1, 2, 3, 4, 5],
            ticktext=[f"I{k}<br>{IMPACT_SCALE[k]['label']}" for k in range(1, 6)],
            range=[0.5, 5.5],
            fixedrange=True,
        ),
        yaxis=dict(
            title="<b>Probabilitas (Likelihood)</b>",
            tickmode="array",
            tickvals=[1, 2, 3, 4, 5],
            ticktext=[f"L{k} — {LIKELIHOOD_SCALE[k]['label']}" for k in range(1, 6)],
            range=[0.5, 5.5],
            fixedrange=True,
        ),
        height=510,
        margin=dict(l=20, r=20, t=58, b=55),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        showlegend=False,
    )
    _add_source_footer(fig)
    return fig


def build_risk_shift_chart(risks_df: pd.DataFrame, appetite_df: pd.DataFrame) -> go.Figure:
    """Perbandingan skor rata-rata Inherent → Residual → Target vs batas Risk Appetite per kategori."""
    if risks_df.empty:
        return go.Figure()

    agg = (
        risks_df.groupby("category", as_index=False)
        .agg(
            inherent=("inherent_score", "mean"),
            residual=("residual_score", "mean"),
            target=("target_score", "mean"),
        )
        .round(2)
    )
    merged = agg.merge(appetite_df[["category", "appetite_max"]], on="category", how="left")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Inherent (Sebelum Kontrol)",
            x=merged["category"],
            y=merged["inherent"],
            marker_color="#ef4444",
            text=merged["inherent"],
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Residual (Saat Ini)",
            x=merged["category"],
            y=merged["residual"],
            marker_color="#0f4c81",
            text=merged["residual"],
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Target (Pasca Mitigasi)",
            x=merged["category"],
            y=merged["target"],
            marker_color="#10b981",
            text=merged["target"],
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Scatter(
            name="Batas Risk Appetite",
            x=merged["category"],
            y=merged["appetite_max"],
            mode="lines+markers",
            line=dict(color="#f59e0b", width=3, dash="dot"),
            marker=dict(size=9, symbol="diamond", color="#d97706"),
        )
    )

    fig.update_layout(
        title="Gambar 1.2 Rata-Rata Skor Risiko Menurut Kategori dan Batas Selera Risiko, 2026",
        barmode="group",
        yaxis=dict(title="Skor Risiko Rata-Rata (Skala 1–25)", range=[0, 26]),
        xaxis=dict(title=""),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=435,
        margin=dict(l=20, r=20, t=78, b=55),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
    )
    _add_source_footer(fig)
    return fig


def build_category_exposure_chart(risks_df: pd.DataFrame) -> go.Figure:
    """Visualisasi total eksposur finansial (Rp Miliar) berdasarkan kategori risiko."""
    if risks_df.empty:
        return go.Figure()

    agg = (
        risks_df.groupby("category", as_index=False)
        .agg(
            exposure_m=("financial_exposure_idr", "sum"),
            count=("id", "count"),
        )
        .sort_values("exposure_m", ascending=True)
    )
    agg["exposure_b"] = (agg["exposure_m"] / 1000.0).round(2)

    fig = go.Figure(
        go.Bar(
            y=agg["category"],
            x=agg["exposure_b"],
            orientation="h",
            marker_color="#0284c7",
            text=[f"Rp{fmt_desimal(b, 2)} miliar ({c} risiko)" for b, c in zip(agg["exposure_b"], agg["count"])],
            textposition="outside",
        )
    )
    fig.update_layout(
        title="Gambar 1.3 Estimasi Eksposur Finansial Risiko Menurut Kategori (Miliar Rupiah), 2026",
        xaxis=dict(title="Miliar Rupiah", range=[0, max(agg["exposure_b"].max() * 1.42, 1)]),
        yaxis=dict(title=""),
        height=375,
        margin=dict(l=20, r=40, t=52, b=55),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
    )
    _add_source_footer(fig)
    return fig


def _split_items(text: str, max_items: int = 5) -> List[str]:
    raw = [x.strip() for x in str(text).replace("\n", ";").split(";") if x.strip()]
    return raw[:max_items] if raw else ["(Belum dirinci)"]


def _wrap_text(text: str, width: int = 28) -> str:
    words = text.split()
    lines, curr = [], []
    length = 0
    for w in words:
        if length + len(w) + (1 if curr else 0) > width:
            lines.append(" ".join(curr))
            curr = [w]
            length = len(w)
        else:
            curr.append(w)
            length += len(w) + (1 if len(curr) > 1 else 0)
    if curr:
        lines.append(" ".join(curr))
    return "<br>".join(lines[:3])


def build_bowtie_figure(risk_row: pd.Series) -> go.Figure:
    """Diagram Bow-Tie ISO/IEC 31010: Ancaman → Kontrol Preventif → Top Event → Kontrol Mitigatif → Konsekuensi."""
    threats = _split_items(risk_row["causes"], 4)
    prev_ctrls = _split_items(risk_row["preventive_controls"], 4)
    mit_ctrls = _split_items(risk_row["mitigative_controls"], 4)
    conseqs = _split_items(risk_row["consequences"], 4)

    fig = go.Figure()

    def _y_positions(n: int) -> List[float]:
        if n == 1:
            return [0.5]
        return list(np.linspace(0.84, 0.16, n))

    # Garis konektor Bow-Tie
    t_ys = _y_positions(len(threats))
    p_ys = _y_positions(len(prev_ctrls))
    m_ys = _y_positions(len(mit_ctrls))
    c_ys = _y_positions(len(conseqs))

    # Hubungkan Threats -> Preventive -> Center (0.5, 0.5)
    for idx, ty in enumerate(t_ys):
        py = p_ys[min(idx, len(p_ys) - 1)]
        fig.add_shape(type="line", x0=0.14, y0=ty, x1=0.31, y1=py, line=dict(color="#94a3b8", width=1.8))
    for py in p_ys:
        fig.add_shape(type="line", x0=0.33, y0=py, x1=0.50, y1=0.50, line=dict(color="#0284c7", width=2.0))

    # Hubungkan Center -> Mitigative -> Consequences
    for my in m_ys:
        fig.add_shape(type="line", x0=0.50, y0=0.50, x1=0.67, y1=my, line=dict(color="#059669", width=2.0))
    for idx, cy in enumerate(c_ys):
        my = m_ys[min(idx, len(m_ys) - 1)]
        fig.add_shape(type="line", x0=0.69, y0=my, x1=0.86, y1=cy, line=dict(color="#94a3b8", width=1.8))

    def _add_box(x: float, y: float, label: str, fill: str, border: str, font_color: str = "#0f172a", width_px: int = 165) -> None:
        fig.add_annotation(
            x=x,
            y=y,
            text=label,
            showarrow=False,
            font=dict(size=10.5, color=font_color),
            align="center",
            bgcolor=fill,
            bordercolor=border,
            borderwidth=1.8,
            borderpad=6,
            width=width_px,
        )

    # Header kolom (gaya formal tanpa emoji berlebih)
    headers = [
        (0.09, "ANCAMAN / PENYEBAB", "#b91c1c"),
        (0.31, "KONTROL PREVENTIF", "#0369a1"),
        (0.50, "PERISTIWA PUNCAK", "#7c2d12"),
        (0.69, "KONTROL MITIGATIF", "#047857"),
        (0.91, "KONSEKUENSI / DAMPAK", "#991b1b"),
    ]
    for hx, htext, hcol in headers:
        fig.add_annotation(x=hx, y=0.98, text=f"<b>{htext}</b>", showarrow=False, font=dict(size=11, color=hcol))

    for ty, text in zip(t_ys, threats):
        _add_box(0.09, ty, _wrap_text(text, 24), "#fef2f2", "#ef4444", "#7f1d1d", 150)

    for py, text in zip(p_ys, prev_ctrls):
        _add_box(0.31, py, _wrap_text(text, 24), "#e0f2fe", "#0284c7", "#0c4a6e", 150)

    res_meta = classify_risk_score(int(risk_row["residual_score"]))
    center_label = (
        f"<b>{risk_row['risk_code']}</b><br>"
        f"{_wrap_text(str(risk_row['title']), 26)}<br><br>"
        f"<b>Residual: {int(risk_row['residual_score'])} ({res_meta.level})</b>"
    )
    _add_box(0.50, 0.50, center_label, res_meta.bg_color, res_meta.color, res_meta.text_color, 175)

    for my, text in zip(m_ys, mit_ctrls):
        _add_box(0.69, my, _wrap_text(text, 24), "#d1fae5", "#10b981", "#064e3b", 150)

    for cy, text in zip(c_ys, conseqs):
        _add_box(0.91, cy, _wrap_text(text, 24), "#fff7ed", "#ea580c", "#7c2d12", 150)

    fig.update_layout(
        title=f"Gambar 4.1 Diagram Bow-Tie Menurut Jalur Penyebab, Kontrol, dan Konsekuensi ({risk_row['risk_code']}), 2026",
        xaxis=dict(range=[-0.02, 1.02], visible=False),
        yaxis=dict(range=[0.0, 1.05], visible=False),
        height=490,
        margin=dict(l=10, r=10, t=52, b=45),
        plot_bgcolor="#f8fafc",
        paper_bgcolor="#ffffff",
    )
    _add_source_footer(fig, "Sumber: Analisis Skenario ISO/IEC 31010:2019 — Sistem Manajemen Risiko Terintegrasi, 2026")
    return fig


def build_fmea_pareto_chart(risks_df: pd.DataFrame) -> go.Figure:
    """Grafik Pareto RPN (Risk Priority Number = S × O × D) untuk teknik FMEA ISO/IEC 31010."""
    if risks_df.empty:
        return go.Figure()

    df = risks_df.sort_values("fmea_rpn", ascending=False).head(12).copy()
    total_rpn = max(df["fmea_rpn"].sum(), 1)
    df["cum_pct"] = (df["fmea_rpn"].cumsum() / total_rpn * 100).round(1)
    colors = ["#dc2626" if r >= 200 else "#ea580c" if r >= 120 else "#0284c7" for r in df["fmea_rpn"]]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["risk_code"],
            y=df["fmea_rpn"],
            name="Skor RPN (S×O×D)",
            marker_color=colors,
            text=df["fmea_rpn"],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>RPN: %{y}<br>%{customdata}<extra></extra>",
            customdata=df["title"],
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["risk_code"],
            y=df["cum_pct"],
            name="Kumulatif (%)",
            yaxis="y2",
            mode="lines+markers",
            line=dict(color="#0f172a", width=2.2),
            marker=dict(size=6),
        )
    )
    fig.add_hline(y=200, line_dash="dash", line_color="#dc2626", annotation_text="Ambang Kritis RPN ≥ 200")

    fig.update_layout(
        title="Gambar 4.2 Diagram Pareto Nilai RPN (FMEA) Menurut Kode Risiko, 2026",
        xaxis=dict(title="Kode Risiko"),
        yaxis=dict(title="Nilai RPN (Maksimal 1.000)", range=[0, max(df["fmea_rpn"].max() * 1.25, 250)]),
        yaxis2=dict(title="Persentase Kumulatif (persen)", overlaying="y", side="right", range=[0, 108]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=420,
        margin=dict(l=20, r=30, t=68, b=55),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
    )
    _add_source_footer(fig, "Sumber: Penilaian FMEA ISO/IEC 31010:2019 — Sistem Manajemen Risiko Terintegrasi, 2026")
    return fig


def build_ims_coverage_chart(ims_df: pd.DataFrame) -> go.Figure:
    """Distribusi risiko lintas standar ISO terintegrasi (IMS)."""
    if ims_df.empty:
        return go.Figure()

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Total Risiko Terpetakan",
            x=ims_df["Nama Singkat"],
            y=ims_df["Jumlah Risiko"],
            marker_color=[ISO_STANDARDS_CATALOG[s]["color"] for s in ims_df["Standar ISO"]],
            text=ims_df["Jumlah Risiko"],
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Tinggi / Ekstrem",
            x=ims_df["Nama Singkat"],
            y=ims_df["Tinggi / Ekstrem"],
            marker_color="#f97316",
            text=ims_df["Tinggi / Ekstrem"],
            textposition="outside",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Melebihi Risk Appetite",
            x=ims_df["Nama Singkat"],
            y=ims_df["Melebihi Appetite"],
            marker_color="#dc2626",
            text=ims_df["Melebihi Appetite"],
            textposition="outside",
        )
    )

    fig.update_layout(
        title="Gambar 7.1 Sebaran Risiko Menurut Standar ISO Terintegrasi (IMS), 2026",
        barmode="group",
        yaxis=dict(title="Jumlah Risiko", range=[0, max(ims_df["Jumlah Risiko"].max() + 3, 5)]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=410,
        margin=dict(l=20, r=20, t=72, b=55),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
    )
    _add_source_footer(fig)
    return fig


def build_maturity_radar_chart(maturity_df: pd.DataFrame) -> go.Figure:
    """Radar Chart Maturitas ISO 31000:2018 (8 Prinsip + 6 Kerangka Kerja)."""
    if maturity_df.empty:
        return go.Figure()

    labels = [f"{r['dimension_code']}: {r['name'][:18]}" for _, r in maturity_df.iterrows()]
    curr = maturity_df["current_score"].tolist()
    targ = maturity_df["target_score"].tolist()

    # Tutup poligon radar
    labels_closed = labels + [labels[0]]
    curr_closed = curr + [curr[0]]
    targ_closed = targ + [targ[0]]

    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=targ_closed,
            theta=labels_closed,
            fill="toself",
            fillcolor="rgba(16, 185, 129, 0.14)",
            line=dict(color="#10b981", width=2, dash="dash"),
            name="Target Maturitas",
        )
    )
    fig.add_trace(
        go.Scatterpolar(
            r=curr_closed,
            theta=labels_closed,
            fill="toself",
            fillcolor="rgba(15, 76, 129, 0.28)",
            line=dict(color="#0f4c81", width=2.8),
            name="Skor Maturitas Saat Ini",
        )
    )

    fig.update_layout(
        title="Gambar 7.2 Profil Maturitas Penerapan ISO 31000:2018 Menurut Dimensi (Skala 1–5), 2026",
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 5], tickvals=[1, 2, 3, 4, 5]),
            angularaxis=dict(tickfont=dict(size=10)),
        ),
        legend=dict(orientation="h", yanchor="bottom", y=-0.16, xanchor="center", x=0.5),
        height=510,
        margin=dict(l=60, r=60, t=58, b=72),
        paper_bgcolor="#ffffff",
    )
    _add_source_footer(fig)
    return fig


def build_treatment_rosi_chart(treatments_df: pd.DataFrame) -> go.Figure:
    """Analisis Biaya vs Manfaat (Cost-Benefit / ROSI) Rencana Perlakuan Risiko."""
    if treatments_df.empty:
        return go.Figure()

    status_color_map = {
        "Selesai": "#10b981",
        "Berjalan": "#0284c7",
        "Terlambat": "#dc2626",
        "Belum Mulai": "#94a3b8",
    }
    colors = [status_color_map.get(s, "#0284c7") for s in treatments_df["status"]]

    fig = go.Figure(
        go.Scatter(
            x=treatments_df["budget_idr_m"],
            y=treatments_df["expected_exposure_reduction_idr_m"],
            mode="markers+text",
            text=treatments_df["action_code"],
            textposition="top center",
            marker=dict(
                size=(treatments_df["progress_pct"].clip(lower=20) / 3.0) + 10,
                color=colors,
                opacity=0.88,
                line=dict(width=1.5, color="#ffffff"),
            ),
            hovertemplate=(
                "<b>%{text}</b> — %{customdata[0]}<br>"
                "Risiko: %{customdata[1]}<br>"
                "Anggaran Mitigasi: Rp %{x:,.0f} Juta<br>"
                "Estimasi Penurunan Eksposur: Rp %{y:,.0f} Juta<br>"
                "ROSI: <b>%{customdata[2]}%</b> | Progres: %{customdata[3]}% (%{customdata[4]})<extra></extra>"
            ),
            customdata=list(
                zip(
                    treatments_df["action_title"],
                    treatments_df["risk_code"],
                    treatments_df["rosi_pct"],
                    treatments_df["progress_pct"],
                    treatments_df["status"],
                )
            ),
        )
    )
    max_val = max(
        float(treatments_df["budget_idr_m"].max()),
        float(treatments_df["expected_exposure_reduction_idr_m"].max()) * 0.3,
        500.0,
    )
    fig.add_shape(
        type="line",
        x0=0, y0=0, x1=max_val, y1=max_val,
        line=dict(color="#94a3b8", dash="dot"),
    )
    fig.update_layout(
        title="Gambar 5.1 Analisis Biaya-Manfaat Perlakuan Risiko (Anggaran terhadap Penurunan Eksposur), 2026",
        xaxis=dict(title="Anggaran Mitigasi (Juta Rupiah)"),
        yaxis=dict(title="Estimasi Penurunan Eksposur (Juta Rupiah)"),
        height=410,
        margin=dict(l=20, r=20, t=58, b=55),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
    )
    _add_source_footer(fig)
    return fig
