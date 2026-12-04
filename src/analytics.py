"""Modul visualisasi analitik ISO 31000:2018, ISO/IEC 31010, dan IMS berbasis Plotly.

Dirancang responsif tanpa tumpang tindih label (zero label overlap) pada lebar layar
desktop maupun laptop, dengan penomoran grafik resmi bergaya publikasi BPS.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.iso_standards import ISO_STANDARDS_CATALOG, classify_risk_score
from src.text_style import fmt_desimal, fmt_rupiah_juta

SHORT_CATEGORY_LABELS: Dict[str, str] = {
    "Kepatuhan & Hukum": "Kepatuhan",
    "Keuangan": "Keuangan",
    "Operasional": "Operasional",
    "Reputasi & ESG": "Reputasi/ESG",
    "Strategis": "Strategis",
    "TI & Keamanan Siber": "TI & Siber",
}


def _cell_zone_value(score: int) -> int:
    if score <= 4:
        return 1  # Rendah
    if score <= 9:
        return 2  # Sedang
    if score <= 15:
        return 3  # Tinggi
    return 4  # Ekstrem


def _grid_offsets(count: int) -> List[Tuple[float, float]]:
    """Posisi koordinat rapi (dx, dy) dalam satu sel 1×1 agar lingkaran nomor tidak saling menumpuk."""
    if count == 1:
        return [(0.0, 0.0)]
    if count == 2:
        return [(-0.19, 0.04), (0.19, 0.04)]
    if count == 3:
        return [(-0.20, 0.18), (0.20, 0.18), (0.0, -0.17)]
    if count == 4:
        return [(-0.20, 0.18), (0.20, 0.18), (-0.20, -0.17), (0.20, -0.17)]
    # 5 atau lebih: pola 3 kolom × 2 baris
    coords = [
        (-0.26, 0.19), (0.0, 0.19), (0.26, 0.19),
        (-0.26, -0.16), (0.0, -0.16), (0.26, -0.16),
    ]
    return [coords[i % len(coords)] for i in range(count)]


def build_risk_matrix_5x5(
    risks_df: pd.DataFrame,
    mode: str = "residual",
    title: str = "Gambar 1.1 Peta Profil Risiko 5×5 — Residual (Saat Ini), 2026",
) -> go.Figure:
    """Membuat matriks risiko 5×5 ISO 31000 dengan penomoran lingkaran rapi tanpa tumpang tindih label."""
    l_col = f"{mode}_l"
    i_col = f"{mode}_i"
    s_col = f"{mode}_score"
    lvl_col = f"{mode}_level"

    z_zones = np.zeros((5, 5), dtype=int)
    for l_idx in range(1, 6):
        for i_idx in range(1, 6):
            z_zones[l_idx - 1, i_idx - 1] = _cell_zone_value(l_idx * i_idx)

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

    # Skor sel diletakkan di sudut kanan bawah secara halus
    for l_idx in range(1, 6):
        for i_idx in range(1, 6):
            sc = l_idx * i_idx
            fig.add_annotation(
                x=i_idx + 0.39,
                y=l_idx - 0.39,
                text=f"{sc}",
                showarrow=False,
                font=dict(size=9.5, color="#64748b"),
            )

    if not risks_df.empty:
        # Beri nomor urut konsisten #1..#N sesuai urutan tabel prioritas
        df_indexed = risks_df.reset_index(drop=True)
        grouped: Dict[Tuple[int, int], List[Tuple[int, pd.Series]]] = {}
        for idx_num, row in df_indexed.iterrows():
            key = (int(row[i_col]), int(row[l_col]))
            grouped.setdefault(key, []).append((idx_num + 1, row))

        xs, ys, labels, hovers, marker_colors = [], [], [], [], []
        for (imp, lik), items in grouped.items():
            offsets = _grid_offsets(len(items))
            for (risk_no, row), (dx, dy) in zip(items, offsets):
                xs.append(imp + dx)
                ys.append(lik + dy)
                labels.append(str(risk_no))
                breach_flag = row.get("appetite_status", "Dalam Appetite") != "Dalam Appetite"
                marker_colors.append("#b91c1c" if breach_flag else "#0f4c81")
                hovers.append(
                    f"<b>#{risk_no} • {row['risk_code']}</b><br>"
                    f"{row['title']}<br>"
                    f"Kategori: {row['category']} | Unit: {row['business_unit']}<br>"
                    f"Skor ({mode.title()}): <b>L{row[l_col]} × I{row[i_col]} = {row[s_col]} ({row[lvl_col]})</b><br>"
                    f"Status Selera Risiko: <b>{row.get('appetite_status', '-')}</b> (Maks: {row.get('appetite_max', '-')})<br>"
                    f"Standar ISO: {row['iso_standards']}<br>"
                    f"Estimasi Eksposur: {fmt_rupiah_juta(row['financial_exposure_idr'])}"
                )

        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="markers+text",
                text=labels,
                textposition="middle center",
                textfont=dict(size=10, color="#ffffff", family="Arial Black"),
                marker=dict(
                    size=23,
                    color=marker_colors,
                    line=dict(width=1.8, color="#ffffff"),
                    symbol="circle",
                ),
                hovertemplate="%{customdata}<extra></extra>",
                customdata=hovers,
                name="Risiko",
            )
        )

    fig.update_layout(
        title=dict(text=title, font=dict(size=14, color="#0f172a"), x=0.0, xanchor="left"),
        xaxis=dict(
            title=dict(text="<b>Dampak (Impact / Consequence)</b>", standoff=10),
            tickmode="array",
            tickvals=[1, 2, 3, 4, 5],
            ticktext=["I1<br>Tdk Sig.", "I2<br>Minor", "I3<br>Moderat", "I4<br>Mayor", "I5<br>Katastrofik"],
            tickangle=0,
            tickfont=dict(size=10.5),
            range=[0.5, 5.5],
            fixedrange=True,
        ),
        yaxis=dict(
            title=dict(text="<b>Probabilitas (Likelihood)</b>", standoff=8),
            tickmode="array",
            tickvals=[1, 2, 3, 4, 5],
            ticktext=["L1 — Sgt Jarang", "L2 — Jarang", "L3 — Mungkin", "L4 — Sering", "L5 — Hampir Pasti"],
            tickfont=dict(size=10.5),
            range=[0.5, 5.5],
            fixedrange=True,
        ),
        height=510,
        margin=dict(l=15, r=15, t=52, b=58),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        showlegend=False,
    )
    return fig


def build_risk_shift_chart(risks_df: pd.DataFrame, appetite_df: pd.DataFrame) -> go.Figure:
    """Perbandingan skor rata-rata Inheren → Residual → Target terhadap batas Selera Risiko."""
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
    merged["short_cat"] = merged["category"].map(lambda c: SHORT_CATEGORY_LABELS.get(c, c))

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Inheren",
            x=merged["short_cat"],
            y=merged["inherent"],
            marker_color="#ef4444",
            text=[fmt_desimal(v, 1) for v in merged["inherent"]],
            textposition="outside",
            textfont=dict(size=9),
            cliponaxis=False,
            hovertemplate="<b>%{customdata}</b><br>Inheren: %{y:.2f}<extra></extra>",
            customdata=merged["category"],
        )
    )
    fig.add_trace(
        go.Bar(
            name="Residual",
            x=merged["short_cat"],
            y=merged["residual"],
            marker_color="#0f4c81",
            text=[fmt_desimal(v, 1) for v in merged["residual"]],
            textposition="inside",
            insidetextanchor="end",
            textfont=dict(size=8.5, color="#ffffff"),
            hovertemplate="<b>%{customdata}</b><br>Residual: %{y:.2f}<extra></extra>",
            customdata=merged["category"],
        )
    )
    fig.add_trace(
        go.Bar(
            name="Target",
            x=merged["short_cat"],
            y=merged["target"],
            marker_color="#10b981",
            text=[fmt_desimal(v, 1) for v in merged["target"]],
            textposition="inside",
            insidetextanchor="end",
            textfont=dict(size=8.5, color="#ffffff"),
            hovertemplate="<b>%{customdata}</b><br>Target: %{y:.2f}<extra></extra>",
            customdata=merged["category"],
        )
    )
    fig.add_trace(
        go.Scatter(
            name="Batas Selera",
            x=merged["short_cat"],
            y=merged["appetite_max"],
            mode="lines+markers",
            line=dict(color="#f59e0b", width=2.5, dash="dot"),
            marker=dict(size=8, symbol="diamond", color="#d97706", line=dict(width=1, color="#ffffff")),
            hovertemplate="<b>%{customdata}</b><br>Batas Selera Risiko: %{y}<extra></extra>",
            customdata=merged["category"],
        )
    )

    max_y = max(float(merged["inherent"].max()) + 4.5, 25.0)
    fig.update_layout(
        title=dict(
            text="Gambar 1.2 Rata-Rata Skor Risiko Menurut Kategori<br>dan Batas Selera Risiko, 2026",
            font=dict(size=13.5, color="#0f172a"),
            x=0.0,
            xanchor="left",
        ),
        barmode="group",
        bargap=0.22,
        bargroupgap=0.06,
        yaxis=dict(
            title=dict(text="Skor Rata-Rata (1–25)", font=dict(size=11)),
            range=[0, max_y],
            dtick=5,
        ),
        xaxis=dict(title="", tickangle=0, tickfont=dict(size=10)),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="left",
            x=0.0,
            font=dict(size=10),
        ),
        height=395,
        margin=dict(l=15, r=15, t=92, b=38),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
    )
    return fig


def build_category_exposure_chart(risks_df: pd.DataFrame) -> go.Figure:
    """Visualisasi total estimasi eksposur finansial menurut kategori risiko tanpa pemotongan label."""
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
    agg["short_cat"] = agg["category"].map(lambda c: SHORT_CATEGORY_LABELS.get(c, c))

    fig = go.Figure(
        go.Bar(
            y=agg["short_cat"],
            x=agg["exposure_b"],
            orientation="h",
            marker_color="#0284c7",
            text=[f"Rp{fmt_desimal(b, 2)} M ({c})" for b, c in zip(agg["exposure_b"], agg["count"])],
            textposition="outside",
            textfont=dict(size=10, color="#0f172a"),
            cliponaxis=False,
            hovertemplate="<b>%{customdata[0]}</b><br>Eksposur: Rp%{x:.2f} miliar<br>Jumlah Risiko: %{customdata[1]}<extra></extra>",
            customdata=list(zip(agg["category"], agg["count"])),
        )
    )
    max_x = max(float(agg["exposure_b"].max()) * 1.48, 1.0)
    fig.update_layout(
        title=dict(
            text="Gambar 1.3 Estimasi Eksposur Finansial Menurut Kategori<br>(Miliar Rupiah dan Jumlah Risiko), 2026",
            font=dict(size=13.5, color="#0f172a"),
            x=0.0,
            xanchor="left",
        ),
        xaxis=dict(title=dict(text="Miliar Rupiah", font=dict(size=11)), range=[0, max_x]),
        yaxis=dict(title="", tickfont=dict(size=10.5)),
        height=345,
        margin=dict(l=10, r=25, t=68, b=42),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
    )
    return fig


def _split_items(text: str, max_items: int = 5) -> List[str]:
    raw = [x.strip() for x in str(text).replace("\n", ";").split(";") if x.strip()]
    return raw[:max_items] if raw else ["(Belum dirinci)"]


def _wrap_text(text: str, width: int = 24) -> str:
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
    """Diagram Bow-Tie ISO/IEC 31010: Ancaman → Kontrol Preventif → Peristiwa Puncak → Kontrol Mitigatif → Konsekuensi."""
    threats = _split_items(risk_row["causes"], 4)
    prev_ctrls = _split_items(risk_row["preventive_controls"], 4)
    mit_ctrls = _split_items(risk_row["mitigative_controls"], 4)
    conseqs = _split_items(risk_row["consequences"], 4)

    fig = go.Figure()

    def _y_positions(n: int) -> List[float]:
        if n == 1:
            return [0.48]
        return list(np.linspace(0.82, 0.14, n))

    t_ys = _y_positions(len(threats))
    p_ys = _y_positions(len(prev_ctrls))
    m_ys = _y_positions(len(mit_ctrls))
    c_ys = _y_positions(len(conseqs))

    for idx, ty in enumerate(t_ys):
        py = p_ys[min(idx, len(p_ys) - 1)]
        fig.add_shape(type="line", x0=0.14, y0=ty, x1=0.31, y1=py, line=dict(color="#94a3b8", width=1.8))
    for py in p_ys:
        fig.add_shape(type="line", x0=0.33, y0=py, x1=0.50, y1=0.48, line=dict(color="#0284c7", width=2.0))

    for my in m_ys:
        fig.add_shape(type="line", x0=0.50, y0=0.48, x1=0.67, y1=my, line=dict(color="#059669", width=2.0))
    for idx, cy in enumerate(c_ys):
        my = m_ys[min(idx, len(m_ys) - 1)]
        fig.add_shape(type="line", x0=0.69, y0=my, x1=0.86, y1=cy, line=dict(color="#94a3b8", width=1.8))

    def _add_box(x: float, y: float, label: str, fill: str, border: str, font_color: str = "#0f172a", width_px: int = 155) -> None:
        fig.add_annotation(
            x=x,
            y=y,
            text=label,
            showarrow=False,
            font=dict(size=10, color=font_color),
            align="center",
            bgcolor=fill,
            bordercolor=border,
            borderwidth=1.6,
            borderpad=6,
            width=width_px,
        )

    headers = [
        (0.09, "ANCAMAN / PENYEBAB", "#b91c1c"),
        (0.31, "KONTROL PREVENTIF", "#0369a1"),
        (0.50, "PERISTIWA PUNCAK", "#7c2d12"),
        (0.69, "KONTROL MITIGATIF", "#047857"),
        (0.91, "KONSEKUENSI / DAMPAK", "#991b1b"),
    ]
    for hx, htext, hcol in headers:
        fig.add_annotation(x=hx, y=0.97, text=f"<b>{htext}</b>", showarrow=False, font=dict(size=10.5, color=hcol))

    for ty, text in zip(t_ys, threats):
        _add_box(0.09, ty, _wrap_text(text, 22), "#fef2f2", "#ef4444", "#7f1d1d", 145)

    for py, text in zip(p_ys, prev_ctrls):
        _add_box(0.31, py, _wrap_text(text, 22), "#e0f2fe", "#0284c7", "#0c4a6e", 145)

    res_meta = classify_risk_score(int(risk_row["residual_score"]))
    center_label = (
        f"<b>{risk_row['risk_code']}</b><br>"
        f"{_wrap_text(str(risk_row['title']), 24)}<br><br>"
        f"<b>Residual: {int(risk_row['residual_score'])} ({res_meta.level})</b>"
    )
    _add_box(0.50, 0.48, center_label, res_meta.bg_color, res_meta.color, res_meta.text_color, 170)

    for my, text in zip(m_ys, mit_ctrls):
        _add_box(0.69, my, _wrap_text(text, 22), "#d1fae5", "#10b981", "#064e3b", 145)

    for cy, text in zip(c_ys, conseqs):
        _add_box(0.91, cy, _wrap_text(text, 22), "#fff7ed", "#ea580c", "#7c2d12", 145)

    fig.update_layout(
        title=dict(
            text=f"Gambar 4.1 Diagram Bow-Tie Menurut Jalur Penyebab, Kontrol, dan Konsekuensi ({risk_row['risk_code']}), 2026",
            font=dict(size=14, color="#0f172a"),
            x=0.0,
            xanchor="left",
        ),
        xaxis=dict(range=[-0.02, 1.02], visible=False),
        yaxis=dict(range=[0.0, 1.04], visible=False),
        height=490,
        margin=dict(l=10, r=10, t=52, b=15),
        plot_bgcolor="#f8fafc",
        paper_bgcolor="#ffffff",
    )
    return fig


def build_fmea_pareto_chart(risks_df: pd.DataFrame) -> go.Figure:
    """Grafik Pareto RPN (Risk Priority Number = S × O × D) untuk teknik FMEA ISO/IEC 31010."""
    if risks_df.empty:
        return go.Figure()

    df = risks_df.sort_values("fmea_rpn", ascending=False).head(12).copy()
    total_rpn = max(df["fmea_rpn"].sum(), 1)
    df["cum_pct"] = (df["fmea_rpn"].cumsum() / total_rpn * 100).round(1)
    df["short_code"] = df["risk_code"].str.replace("RSK-", "", regex=False)
    colors = ["#dc2626" if r >= 200 else "#ea580c" if r >= 120 else "#0284c7" for r in df["fmea_rpn"]]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["short_code"],
            y=df["fmea_rpn"],
            name="Skor RPN (S×O×D)",
            marker_color=colors,
            text=df["fmea_rpn"],
            textposition="outside",
            textfont=dict(size=9.5),
            cliponaxis=False,
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<br>RPN: %{y}<extra></extra>",
            customdata=list(zip(df["risk_code"], df["title"])),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["short_code"],
            y=df["cum_pct"],
            name="Kumulatif (persen)",
            yaxis="y2",
            mode="lines+markers",
            line=dict(color="#0f172a", width=2.2),
            marker=dict(size=6),
        )
    )
    fig.add_hline(y=200, line_dash="dash", line_color="#dc2626", annotation_text="Ambang Kritis RPN ≥ 200", annotation_position="top right")

    fig.update_layout(
        title=dict(
            text="Gambar 4.2 Diagram Pareto Nilai RPN (FMEA) Menurut Kode Risiko, 2026",
            font=dict(size=14, color="#0f172a"),
            x=0.0,
            xanchor="left",
        ),
        xaxis=dict(title="Kode Risiko", tickangle=-20, tickfont=dict(size=10)),
        yaxis=dict(title="Nilai RPN (Maksimal 1.000)", range=[0, max(df["fmea_rpn"].max() * 1.25, 260)]),
        yaxis2=dict(title="Kumulatif (persen)", overlaying="y", side="right", range=[0, 110]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=420,
        margin=dict(l=20, r=30, t=72, b=55),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
    )
    return fig


def build_ims_coverage_chart(ims_df: pd.DataFrame) -> go.Figure:
    """Distribusi risiko lintas standar ISO terintegrasi (IMS)."""
    if ims_df.empty:
        return go.Figure()

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Total Risiko",
            x=ims_df["Nama Singkat"],
            y=ims_df["Jumlah Risiko"],
            marker_color=[ISO_STANDARDS_CATALOG[s]["color"] for s in ims_df["Standar ISO"]],
            text=ims_df["Jumlah Risiko"],
            textposition="outside",
            cliponaxis=False,
        )
    )
    fig.add_trace(
        go.Bar(
            name="Tinggi–Ekstrem",
            x=ims_df["Nama Singkat"],
            y=ims_df["Tinggi / Ekstrem"],
            marker_color="#f97316",
            text=ims_df["Tinggi / Ekstrem"],
            textposition="outside",
            cliponaxis=False,
        )
    )
    fig.add_trace(
        go.Bar(
            name="Melampaui Selera",
            x=ims_df["Nama Singkat"],
            y=ims_df["Melebihi Appetite"],
            marker_color="#dc2626",
            text=ims_df["Melebihi Appetite"],
            textposition="outside",
            cliponaxis=False,
        )
    )

    fig.update_layout(
        title=dict(
            text="Gambar 7.1 Sebaran Risiko Menurut Standar ISO Terintegrasi (IMS), 2026",
            font=dict(size=13.5, color="#0f172a"),
            x=0.0,
            xanchor="left",
        ),
        barmode="group",
        yaxis=dict(title="Jumlah Risiko", range=[0, max(int(ims_df["Jumlah Risiko"].max()) + 4, 6)]),
        xaxis=dict(title="", tickangle=0, tickfont=dict(size=10.5)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0.0, font=dict(size=10)),
        height=395,
        margin=dict(l=20, r=20, t=78, b=36),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
    )
    return fig


def build_maturity_radar_chart(maturity_df: pd.DataFrame) -> go.Figure:
    """Radar Chart Maturitas ISO 31000:2018 (8 Prinsip + 6 Kerangka Kerja)."""
    if maturity_df.empty:
        return go.Figure()

    labels = [f"{r['dimension_code']}: {r['name'][:16]}" for _, r in maturity_df.iterrows()]
    curr = maturity_df["current_score"].tolist()
    targ = maturity_df["target_score"].tolist()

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
        title=dict(
            text="Gambar 7.2 Profil Maturitas Penerapan ISO 31000:2018 (Skala 1–5), 2026",
            font=dict(size=13.5, color="#0f172a"),
            x=0.0,
            xanchor="left",
        ),
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 5], tickvals=[1, 2, 3, 4, 5]),
            angularaxis=dict(tickfont=dict(size=9.5)),
        ),
        legend=dict(orientation="h", yanchor="bottom", y=-0.16, xanchor="center", x=0.5),
        height=500,
        margin=dict(l=70, r=70, t=58, b=62),
        paper_bgcolor="#ffffff",
    )
    return fig


def build_treatment_rosi_chart(treatments_df: pd.DataFrame) -> go.Figure:
    """Analisis Biaya-Manfaat (Cost-Benefit / ROSI) Rencana Perlakuan Risiko."""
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
            textfont=dict(size=9.5),
            marker=dict(
                size=(treatments_df["progress_pct"].clip(lower=20) / 3.0) + 10,
                color=colors,
                opacity=0.88,
                line=dict(width=1.5, color="#ffffff"),
            ),
            hovertemplate=(
                "<b>%{text}</b> — %{customdata[0]}<br>"
                "Risiko: %{customdata[1]}<br>"
                "Anggaran Mitigasi: Rp%{x:,.0f} juta<br>"
                "Estimasi Penurunan Eksposur: Rp%{y:,.0f} juta<br>"
                "ROSI: <b>%{customdata[2]} persen</b> | Progres: %{customdata[3]} persen (%{customdata[4]})<extra></extra>"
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
    max_x = max(float(treatments_df["budget_idr_m"].max()) * 1.15, 500.0)
    max_y = max(float(treatments_df["expected_exposure_reduction_idr_m"].max()) * 1.18, 1000.0)
    diag = min(max_x, max_y)
    fig.add_shape(
        type="line",
        x0=0, y0=0, x1=diag, y1=diag,
        line=dict(color="#94a3b8", dash="dot"),
    )
    fig.update_layout(
        title=dict(
            text="Gambar 5.1 Analisis Biaya-Manfaat Perlakuan Risiko (Juta Rupiah), 2026",
            font=dict(size=14, color="#0f172a"),
            x=0.0,
            xanchor="left",
        ),
        xaxis=dict(title="Anggaran Mitigasi (Juta Rupiah)", range=[0, max_x]),
        yaxis=dict(title="Estimasi Penurunan Eksposur (Juta Rupiah)", range=[0, max_y]),
        height=405,
        margin=dict(l=20, r=25, t=58, b=45),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
    )
    return fig
