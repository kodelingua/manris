"""Sistem Manajemen Risiko Terintegrasi berbasis ISO 31000:2018 & IMS.

Mencakup siklus lengkap ISO 31000:2018 (Prinsip, Kerangka Kerja, Konteks, Penilaian,
Perlakuan, Pemantauan KRI & Insiden, Pencatatan/Pelaporan), teknik ISO/IEC 31010
(Matriks 5×5, Bow-Tie, FMEA), serta Integrasi Lintas Standar (ISO 9001, ISO 27001,
ISO 45001, ISO 22301) dengan penyimpanan persisten SQLite.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import List

import pandas as pd
import streamlit as st

from src.analytics import (
    build_bowtie_figure,
    build_category_exposure_chart,
    build_fmea_pareto_chart,
    build_ims_coverage_chart,
    build_maturity_radar_chart,
    build_risk_matrix_5x5,
    build_risk_shift_chart,
    build_treatment_rosi_chart,
)
from src.database import ERMDatabase
from src.iso_standards import (
    BUSINESS_UNITS,
    CONTROL_EFFECTIVENESS_LEVELS,
    IMPACT_SCALE,
    IMS_HLS_CROSSWALK,
    ISO31000_MATURITY_DIMENSIONS,
    ISO31010_TECHNIQUES,
    ISO_STANDARDS_CATALOG,
    LIKELIHOOD_SCALE,
    MATURITY_LEVEL_LABELS,
    RISK_CATEGORIES,
    RISK_LEVELS,
    TREATMENT_OPTIONS,
    classify_risk_score,
)
from src.reporting import (
    dataframe_to_csv_bytes,
    generate_board_report_html,
    generate_excel_workbook,
)
from src.text_style import (
    build_executive_narrative,
    fmt_desimal,
    fmt_persen,
    fmt_rupiah_juta,
)
from src.ui_components import (
    appetite_badge_html,
    inject_custom_css,
    iso_chips_html,
    kri_badge_html,
    render_clause_banner,
    render_hero_header,
    render_kpi_card,
    render_narrative_box,
    risk_level_badge_html,
)

st.set_page_config(
    page_title="ISO 31000:2018 Integrated ERM System",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_custom_css()


@st.cache_resource
def get_db() -> ERMDatabase:
    return ERMDatabase()


db = get_db()
org = db.get_org_profile()
summary = db.get_executive_summary()

# ==============================================================================
# SIDEBAR — IDENTITAS PERAN (THREE LINES MODEL) & NAVIGASI MODUL
# ==============================================================================
with st.sidebar:
    st.markdown("## Sistem Manajemen Risiko ISO")
    st.caption(f"**{org['org_name']}**  \n{org['period']}")

    actor_role = st.selectbox(
        "Peran Aktif (Three Lines Model)",
        [
            "Chief Risk Officer (CRO)",
            "Pemilik Risiko (Lini 1)",
            "Auditor Internal (Lini 3)",
            "Komite Pemantau Risiko / Direksi",
        ],
        key="actor_role_select",
    )
    if "actor_name_input" in st.session_state and (
        "Hendra" in str(st.session_state["actor_name_input"])
        or "Wijaya" in str(st.session_state["actor_name_input"])
    ):
        st.session_state["actor_name_input"] = org["cro_name"]
    actor_name = st.text_input("Nama Pengguna (Jejak Audit)", value=org["cro_name"], key="actor_name_input")

    st.divider()
    NAV_PAGES = [
        "1. Dashboard Eksekutif",
        "2. Konteks dan Kerangka Kerja",
        "3. Register dan Penilaian Risiko",
        "4. Analisis ISO 31010 (Bow-Tie dan FMEA)",
        "5. Perlakuan Risiko dan Mitigasi",
        "6. Pemantauan KRI dan Insiden",
        "7. Integrasi Lintas ISO dan Maturitas",
        "8. Pelaporan, Ekspor, dan Jejak Audit",
    ]
    selected_page = st.radio("Sistematika Modul ISO 31000:2018", NAV_PAGES, key="nav_radio")

    st.divider()
    st.markdown("##### Ikhtisar Indikator Utama")
    c_s1, c_s2 = st.columns(2)
    c_s1.metric("Tinggi–Ekstrem", summary["high_extreme"])
    c_s2.metric("Lampaui Selera", summary["appetite_breach"])
    c_s3, c_s4 = st.columns(2)
    c_s3.metric("KRI Kritis", summary["kri_red"])
    c_s4.metric("Maturitas", f"{fmt_desimal(summary['avg_maturity'])}/5")
    st.caption("Acuan: ISO 31000:2018 • 9001 • 27001 • 45001 • 22301")


# ==============================================================================
# MODUL 1: DASHBOARD EKSEKUTIF
# ==============================================================================
def page_dashboard() -> None:
    render_hero_header(
        title=f"Profil Manajemen Risiko Terintegrasi — {org['org_name']}",
        subtitle=f"{org['industry']} | {org['period']} | Penanggung Jawab: {org['cro_name']}",
        badge_text="ISO 31000:2018 • ISO 9001:2015 • ISO/IEC 27001:2022 • ISO 45001:2018 • ISO 22301:2019",
    )

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card(
            "Risiko Aktif",
            f"{summary['active_risks']} dari {summary['total_risks']}",
            f"Tingkat Tinggi–Ekstrem: {summary['high_extreme']} risiko",
            "#0f4c81",
        )
    with k2:
        render_kpi_card(
            "Melampaui Selera Risiko",
            f"{summary['appetite_breach']} risiko",
            f"Rata-rata Residual: {fmt_desimal(summary['avg_residual'])} (Inheren: {fmt_desimal(summary['avg_inherent'])})",
            "#dc2626" if summary["appetite_breach"] > 0 else "#16a34a",
        )
    with k3:
        render_kpi_card(
            "Progres Perlakuan Risiko",
            fmt_persen(summary["avg_mitigation_pct"]),
            f"{summary['total_treatments']} rencana • Terlambat: {summary['overdue_treatments']}",
            "#0284c7",
        )
    with k4:
        render_kpi_card(
            "Indikator Peringatan (KRI)",
            f"{summary['kri_red']} Merah | {summary['kri_amber']} Kuning",
            f"Zona Hijau (Aman): {summary['kri_green']} dari {summary['total_kris']} indikator",
            "#d97706" if summary["kri_red"] > 0 else "#16a34a",
        )
    with k5:
        render_kpi_card(
            "Eksposur dan Maturitas",
            fmt_rupiah_juta(summary["total_exposure_idr_m"]),
            f"Maturitas ISO 31000: {fmt_desimal(summary['avg_maturity'])} / 5,00",
            "#059669",
        )

    risks_df = db.get_risks_df()
    appetite_df = db.get_risk_appetite_df()
    ims_df = db.get_ims_coverage_df()
    kris_df = db.get_kris_df()
    treatments_df = db.get_treatments_df()
    narasi = build_executive_narrative(org, summary, risks_df, kris_df, treatments_df)

    render_narrative_box(
        "RINGKASAN EKSEKUTIF PROFIL RISIKO TERINTEGRASI",
        [narasi["profil_risiko"], narasi["mitigasi_dan_kri"]],
    )

    col_left, col_right = st.columns([1.25, 1.0], gap="medium")
    with col_left:
        matrix_mode_label = st.radio(
            "Pilihan Tampilan Peta Risiko 5×5:",
            ["Residual (Saat Ini)", "Inheren (Sebelum Kontrol)", "Target (Pasca Mitigasi)"],
            horizontal=True,
            key="dash_matrix_mode",
        )
        mode_key = (
            "residual"
            if "Residual" in matrix_mode_label
            else "inherent"
            if "Inheren" in matrix_mode_label
            else "target"
        )
        fig_mat = build_risk_matrix_5x5(
            risks_df,
            mode=mode_key,
            title=f"Gambar 1.1 Peta Profil Risiko 5×5 — {matrix_mode_label}, 2026",
        )
        st.plotly_chart(fig_mat, use_container_width=True)
        if not risks_df.empty:
            idx_chips = " &nbsp;•&nbsp; ".join(
                f"<b>#{i + 1}</b> {r['risk_code'].replace('RSK-', '')}"
                for i, (_, r) in enumerate(risks_df.reset_index(drop=True).iterrows())
            )
            st.markdown(
                f"<div style='font-size:0.78rem;color:#334155;background:#f8fafc;border:1px solid #e2e8f0;"
                f"border-radius:6px;padding:0.5rem 0.7rem;line-height:1.55;'>"
                f"<b>Indeks Nomor Peta:</b> {idx_chips}</div>",
                unsafe_allow_html=True,
            )
        st.caption(
            "Keterangan: Lingkaran merah mengindikasikan risiko melampaui batas selera risiko (Risk Appetite); "
            "lingkaran biru berada dalam batas selera risiko. Arahkan kursor pada nomor untuk detail lengkap. "
            f"Sumber: Sistem Manajemen Risiko Terintegrasi ({org['org_name']}), 2026."
        )

    with col_right:
        st.plotly_chart(build_risk_shift_chart(risks_df, appetite_df), use_container_width=True)
        st.caption(f"Sumber: Sistem Manajemen Risiko Terintegrasi ({org['org_name']}), 2026.")
        st.plotly_chart(build_category_exposure_chart(risks_df), use_container_width=True)
        st.caption(f"Sumber: Sistem Manajemen Risiko Terintegrasi ({org['org_name']}), 2026.")

    st.divider()
    c_top, c_ims = st.columns([1.25, 1.0], gap="medium")
    with c_top:
        st.subheader("Tabel 1.1 Daftar Risiko Prioritas Menurut Skor Residual, 2026")
        if not risks_df.empty:
            top_raw = risks_df.reset_index(drop=True).head(6).copy()
            top_raw.insert(0, "No", range(1, len(top_raw) + 1))
            top_df = top_raw[
                [
                    "No",
                    "risk_code",
                    "title",
                    "category",
                    "inherent_score",
                    "residual_score",
                    "residual_level",
                    "appetite_status",
                    "financial_exposure_idr",
                ]
            ].rename(
                columns={
                    "No": "#",
                    "risk_code": "Kode",
                    "title": "Peristiwa Risiko",
                    "category": "Kategori",
                    "inherent_score": "Inheren",
                    "residual_score": "Residual",
                    "residual_level": "Tingkat",
                    "appetite_status": "Status Selera Risiko",
                    "financial_exposure_idr": "Eksposur (Juta Rp)",
                }
            )
            st.dataframe(top_df, use_container_width=True, hide_index=True)
            st.caption(f"Sumber: Sistem Manajemen Risiko Terintegrasi ({org['org_name']}), 2026.")

    with c_ims:
        st.subheader("Sebaran Risiko Lintas Standar ISO (IMS)")
        st.plotly_chart(build_ims_coverage_chart(ims_df), use_container_width=True)
        st.caption(f"Sumber: Sistem Manajemen Risiko Terintegrasi ({org['org_name']}), 2026.")


# ==============================================================================
# MODUL 2: KONTEKS ORGANISASI & KERANGKA KERJA (KLAUSUL 4, 5, 6.2 & 6.3)
# ==============================================================================
def page_context_framework() -> None:
    render_hero_header(
        title="Konteks Organisasi, Kriteria & Kerangka Kerja",
        subtitle="ISO 31000:2018 Klausul 5 (Kerangka Kerja), Klausul 6.2 (Komunikasi & Konsultasi) dan Klausul 6.3 (Lingkup, Konteks & Kriteria).",
    )
    render_clause_banner(
        "ISO 31000:2018 Klausul 5 & 6.3",
        "Menetapkan sasaran strategis, batas Risk Appetite & Risk Tolerance, isu internal/eksternal (SWOT & PESTLE), pemangku kepentingan, serta skala kriteria 5×5.",
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Profil dan Selera Risiko",
            "Konteks SWOT dan PESTLE",
            "Pemangku Kepentingan (Kl. 6.2)",
            "Kriteria Matriks 5×5",
        ]
    )

    with tab1:
        st.subheader("Profil Organisasi dan Pernyataan Kebijakan Manajemen Risiko")
        with st.form("org_profile_form"):
            c1, c2 = st.columns(2)
            org_name = c1.text_input("Nama Organisasi", value=org["org_name"])
            industry = c2.text_input("Sektor / Industri", value=org["industry"])
            c3, c4 = st.columns(2)
            period = c3.text_input("Periode Siklus ERM", value=org["period"])
            cro_name = c4.text_input("Chief Risk Officer / Penanggung Jawab", value=org["cro_name"])
            strategic_objectives = st.text_area("Sasaran Strategis Organisasi", value=org["strategic_objectives"], height=90)
            erm_policy = st.text_area("Kebijakan Manajemen Risiko Terintegrasi", value=org["erm_policy"], height=90)
            if st.form_submit_button("💾 Simpan Profil & Kebijakan", type="primary"):
                db.update_org_profile(
                    {
                        "org_name": org_name,
                        "industry": industry,
                        "period": period,
                        "cro_name": cro_name,
                        "strategic_objectives": strategic_objectives,
                        "erm_policy": erm_policy,
                    },
                    actor_role,
                    actor_name,
                )
                st.success("Profil organisasi & kebijakan ERM berhasil diperbarui.")
                st.rerun()

        st.divider()
        st.subheader("Tabel 2.1 Batas Selera Risiko (Risk Appetite) dan Toleransi Menurut Kategori, 2026")
        app_df = db.get_risk_appetite_df()
        st.dataframe(
            app_df[["category", "stance", "appetite_max", "tolerance_max", "statement"]].rename(
                columns={
                    "category": "Kategori Risiko",
                    "stance": "Sikap Risiko",
                    "appetite_max": "Batas Appetite (Maks)",
                    "tolerance_max": "Batas Toleransi (Maks)",
                    "statement": "Pernyataan Risk Appetite",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

        with st.expander("✏️ Ubah Batas Risk Appetite & Tolerance"):
            cat_pick = st.selectbox("Pilih Kategori", RISK_CATEGORIES, key="app_cat_pick")
            cur_row = app_df[app_df["category"] == cat_pick].iloc[0]
            with st.form("edit_appetite_form"):
                ca1, ca2, ca3 = st.columns(3)
                new_app = ca1.slider("Batas Risk Appetite (Skor Maks)", 1, 20, int(cur_row["appetite_max"]))
                new_tol = ca2.slider("Batas Risk Tolerance (Eskalasi)", new_app, 25, max(int(cur_row["tolerance_max"]), new_app))
                new_stance = ca3.text_input("Sikap Risiko (Stance)", value=str(cur_row["stance"]))
                new_stmt = st.text_area("Pernyataan Risk Appetite", value=str(cur_row["statement"]))
                if st.form_submit_button("Simpan Perubahan Appetite", type="primary"):
                    db.update_risk_appetite(cat_pick, new_app, new_tol, new_stance, new_stmt, actor_role, actor_name)
                    st.success(f"Risk Appetite kategori **{cat_pick}** diperbarui.")
                    st.rerun()

    with tab2:
        ctx_df = db.get_context_items_df()
        fw_filter = st.radio("Filter Kerangka Konteks:", ["Semua", "SWOT", "PESTLE"], horizontal=True)
        view_ctx = ctx_df if fw_filter == "Semua" else ctx_df[ctx_df["framework"] == fw_filter]
        st.dataframe(
            view_ctx[["id", "framework", "dimension", "title", "description", "impact_direction", "priority"]].rename(
                columns={
                    "id": "ID",
                    "framework": "Kerangka",
                    "dimension": "Dimensi",
                    "title": "Isu Strategis",
                    "description": "Deskripsi",
                    "impact_direction": "Arah Dampak",
                    "priority": "Prioritas",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

        col_add, col_del = st.columns([2, 1])
        with col_add:
            with st.expander("➕ Tambah Isu Konteks (SWOT / PESTLE)"):
                with st.form("add_ctx_form"):
                    fc1, fc2, fc3 = st.columns(3)
                    fw = fc1.selectbox("Kerangka", ["SWOT", "PESTLE"])
                    dim_opts = (
                        ["Strengths (Kekuatan)", "Weaknesses (Kelemahan)", "Opportunities (Peluang)", "Threats (Ancaman)"]
                        if fw == "SWOT"
                        else ["Political & Legal", "Economic", "Social", "Technological", "Environmental & Social"]
                    )
                    dim = fc2.selectbox("Dimensi", dim_opts)
                    prio = fc3.selectbox("Prioritas", ["Tinggi", "Sedang", "Rendah"])
                    title = st.text_input("Judul Isu Internal/Eksternal")
                    desc = st.text_area("Deskripsi Dampak Terhadap Sasaran")
                    direction = st.selectbox("Arah Dampak", ["Negatif / Ancaman", "Positif / Peluang", "Campuran"])
                    if st.form_submit_button("Tambah Isu Konteks", type="primary"):
                        if title.strip():
                            db.add_context_item(
                                {
                                    "framework": fw,
                                    "dimension": dim,
                                    "title": title,
                                    "description": desc,
                                    "impact_direction": direction,
                                    "priority": prio,
                                },
                                actor_role,
                                actor_name,
                            )
                            st.success("Isu konteks berhasil ditambahkan.")
                            st.rerun()
                        else:
                            st.error("Judul isu tidak boleh kosong.")
        with col_del:
            if not ctx_df.empty:
                with st.expander("🗑️ Hapus Isu Konteks"):
                    del_id = st.selectbox(
                        "Pilih ID Isu",
                        ctx_df["id"].tolist(),
                        format_func=lambda x: f"#{x} — {ctx_df[ctx_df['id']==x]['title'].values[0][:35]}",
                    )
                    if st.button("Hapus Isu Terpilih"):
                        db.delete_context_item(del_id, actor_role, actor_name)
                        st.warning("Item konteks dihapus.")
                        st.rerun()

    with tab3:
        st.subheader("Daftar Pemangku Kepentingan & Rencana Komunikasi (ISO 31000 Kl. 6.2)")
        stkh_df = db.get_stakeholders_df()
        st.dataframe(
            stkh_df[["id", "name", "group_type", "interest_level", "influence_level", "communication_channel", "frequency", "expectations"]].rename(
                columns={
                    "id": "ID",
                    "name": "Pemangku Kepentingan",
                    "group_type": "Kelompok",
                    "interest_level": "Kepentingan",
                    "influence_level": "Pengaruh",
                    "communication_channel": "Kanal Komunikasi",
                    "frequency": "Frekuensi",
                    "expectations": "Harapan & Kebutuhan",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )
        with st.expander("➕ Tambah Pemangku Kepentingan"):
            with st.form("add_stkh_form"):
                sc1, sc2, sc3 = st.columns(3)
                s_name = sc1.text_input("Nama Pemangku Kepentingan")
                s_grp = sc2.selectbox("Kelompok", ["Internal", "Eksternal"])
                s_freq = sc3.selectbox("Frekuensi Komunikasi", ["Mingguan", "Bulanan", "Triwulanan", "Semesteran", "Tahunan", "Insidental"])
                sc4, sc5, sc6 = st.columns(3)
                s_int = sc4.selectbox("Tingkat Kepentingan", ["Tinggi", "Sedang", "Rendah"])
                s_inf = sc5.selectbox("Tingkat Pengaruh", ["Tinggi", "Sedang", "Rendah"])
                s_ch = sc6.text_input("Kanal Komunikasi", value="Rapat & Laporan Berkala")
                s_exp = st.text_area("Harapan / Kebutuhan Terkait Risiko")
                if st.form_submit_button("Simpan Pemangku Kepentingan", type="primary"):
                    if s_name.strip():
                        db.add_stakeholder(
                            {
                                "name": s_name,
                                "group_type": s_grp,
                                "interest_level": s_int,
                                "influence_level": s_inf,
                                "communication_channel": s_ch,
                                "frequency": s_freq,
                                "expectations": s_exp,
                            },
                            actor_role,
                            actor_name,
                        )
                        st.success("Pemangku kepentingan ditambahkan.")
                        st.rerun()

    with tab4:
        st.subheader("Skala Kriteria Risiko Korporat 5×5 (ISO 31000 Kl. 6.3.4)")
        cl1, cl2 = st.columns([1, 1.5])
        with cl1:
            st.markdown("##### Skala Probabilitas (Likelihood 1–5)")
            lik_df = pd.DataFrame(
                [
                    {"Skor": k, "Kode": v["code"], "Label": v["label"], "Probabilitas": v["probability"], "Frekuensi": v["frequency"]}
                    for k, v in LIKELIHOOD_SCALE.items()
                ]
            )
            st.dataframe(lik_df, use_container_width=True, hide_index=True)

            st.markdown("##### Pemetaan Tingkat Risiko & Eskalasi")
            lvl_df = pd.DataFrame(
                [
                    {
                        "Level": m.level,
                        "Rentang Skor": f"{m.min_score} – {m.max_score}",
                        "Otoritas Eskalasi": m.escalation,
                        "Siklus Tinjauan": m.review_cycle,
                    }
                    for m in RISK_LEVELS
                ]
            )
            st.dataframe(lvl_df, use_container_width=True, hide_index=True)

        with cl2:
            st.markdown("##### Skala Dampak Multi-Dimensi (Impact 1–5)")
            imp_df = pd.DataFrame(
                [
                    {
                        "Skor": f"{k} ({v['label']})",
                        "Finansial": v["financial"],
                        "Operasional": v["operational"],
                        "Kepatuhan / Hukum": v["compliance"],
                        "Reputasi": v["reputation"],
                        "K3 / Keselamatan (ISO 45001)": v["hse"],
                    }
                    for k, v in IMPACT_SCALE.items()
                ]
            )
            st.dataframe(imp_df, use_container_width=True, hide_index=True)


# ==============================================================================
# MODUL 3: REGISTER RISIKO & PENILAIAN (ISO 31000 KLAUSUL 6.4)
# ==============================================================================
def page_risk_register() -> None:
    render_hero_header(
        title="Register Risiko Terintegrasi & Penilaian 5×5",
        subtitle="ISO 31000:2018 Klausul 6.4 — Identifikasi, Analisis (Inherent, Kontrol, Residual, Target), dan Evaluasi terhadap Risk Appetite.",
    )

    risks_df = db.get_risks_df()
    tab_reg, tab_form = st.tabs(["Daftar dan Detail Register Risiko", "Tambah atau Perbarui Risiko"])

    with tab_reg:
        f1, f2, f3, f4, f5 = st.columns(5)
        cat_f = f1.multiselect("Kategori", RISK_CATEGORIES)
        bu_f = f2.multiselect("Unit Bisnis", BUSINESS_UNITS)
        iso_f = f3.multiselect("Standar ISO", list(ISO_STANDARDS_CATALOG.keys()))
        lvl_f = f4.multiselect("Level Residual", ["Ekstrem", "Tinggi", "Sedang", "Rendah"])
        app_f = f5.selectbox("Status Appetite", ["Semua", "Melebihi Toleransi", "Melebihi Appetite", "Dalam Appetite"])

        filtered = risks_df.copy()
        if cat_f:
            filtered = filtered[filtered["category"].isin(cat_f)]
        if bu_f:
            filtered = filtered[filtered["business_unit"].isin(bu_f)]
        if iso_f:
            mask = filtered["iso_standards"].apply(lambda s: any(std in str(s) for std in iso_f))
            filtered = filtered[mask]
        if lvl_f:
            filtered = filtered[filtered["residual_level"].isin(lvl_f)]
        if app_f != "Semua":
            filtered = filtered[filtered["appetite_status"] == app_f]

        st.caption(f"Menampilkan **{len(filtered)}** dari **{len(risks_df)}** risiko terdaftar.")
        if not filtered.empty:
            display_df = filtered[
                [
                    "risk_code",
                    "title",
                    "category",
                    "business_unit",
                    "risk_owner",
                    "inherent_score",
                    "control_effectiveness",
                    "residual_score",
                    "residual_level",
                    "appetite_status",
                    "target_score",
                    "financial_exposure_idr",
                    "iso_standards",
                    "status",
                ]
            ].rename(
                columns={
                    "risk_code": "Kode",
                    "title": "Judul Risiko",
                    "category": "Kategori",
                    "business_unit": "Unit Bisnis",
                    "risk_owner": "Risk Owner",
                    "inherent_score": "Inherent",
                    "control_effectiveness": "Efektivitas Kontrol",
                    "residual_score": "Residual",
                    "residual_level": "Level",
                    "appetite_status": "Status Appetite",
                    "target_score": "Target",
                    "financial_exposure_idr": "Eksposur (Rp Jt)",
                    "iso_standards": "Integrasi ISO",
                    "status": "Status",
                }
            )
            st.dataframe(display_df, use_container_width=True, hide_index=True)

            st.subheader("Inspeksi Profil Detail Risiko")
            selected_code = st.selectbox(
                "Pilih Risiko untuk melihat profil lengkap & kartu kontrol:",
                filtered["risk_code"].tolist(),
                format_func=lambda c: f"{c} — {filtered[filtered['risk_code']==c]['title'].values[0]}",
            )
            row = filtered[filtered["risk_code"] == selected_code].iloc[0]

            st.markdown(
                f"""
                <div class="risk-detail-box">
                    <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center;">
                        <div>
                            <strong style="font-size:1.08rem;color:#0f4c81;">{row['risk_code']} — {row['title']}</strong><br>
                            <span style="font-size:0.85rem;color:#475569;">
                                Kategori: <b>{row['category']}</b> | Unit: <b>{row['business_unit']}</b> | Risk Owner: <b>{row['risk_owner']}</b>
                            </span>
                        </div>
                        <div>
                            {risk_level_badge_html(int(row['residual_score']))}
                            {appetite_badge_html(str(row['appetite_status']))}
                        </div>
                    </div>
                    <div style="margin-top:8px;">{iso_chips_html(str(row['iso_standards']))}
                        <span style="font-size:0.82rem;color:#475569;margin-left:6px;"><b>Klausul:</b> {row['iso_clauses']}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            dc1, dc2, dc3, dc4 = st.columns(4)
            dc1.metric("Skor Inherent", f"{int(row['inherent_score'])} (L{int(row['inherent_l'])}×I{int(row['inherent_i'])})", row["inherent_level"])
            dc2.metric("Skor Residual", f"{int(row['residual_score'])} (L{int(row['residual_l'])}×I{int(row['residual_i'])})", f"Turun {row['risk_reduction_pct']}%")
            dc3.metric("Skor Target", f"{int(row['target_score'])} (L{int(row['target_l'])}×I{int(row['target_i'])})", f"Appetite ≤ {int(row['appetite_max'])}")
            dc4.metric("Eksposur Finansial", f"Rp {row['financial_exposure_idr']:,.1f} Jt", f"RPN FMEA: {int(row['fmea_rpn'])}")

            i1, i2 = st.columns(2)
            with i1:
                st.markdown(f"**Sasaran Terdampak:** {row['objective_affected']}")
                st.markdown(f"**Deskripsi Peristiwa:** {row['event_description']}")
                st.markdown(f"**Akar Penyebab / Ancaman:** {row['causes']}")
                st.markdown(f"**Konsekuensi / Dampak:** {row['consequences']}")
            with i2:
                st.markdown(f"**Kontrol Preventif Eksisting:** {row['preventive_controls']}")
                st.markdown(f"**Kontrol Mitigatif / Pemulihan:** {row['mitigative_controls']}")
                st.markdown(f"**Efektivitas Kontrol:** {row['control_effectiveness']} | **Opsi Perlakuan:** {row['treatment_option']}")
                st.markdown(f"**Tinjauan Terakhir:** {row['last_reviewed']} | **Eskalasi:** {classify_risk_score(int(row['residual_score'])).escalation}")

            with st.expander("🗑️ Hapus Risiko Ini (Tindakan Permanen)"):
                st.warning("Menghapus risiko akan menghapus rencana perlakuan dan KRI yang terkait langsung.")
                if st.button(f"Konfirmasi Hapus {row['risk_code']}", type="secondary"):
                    db.delete_risk(int(row["id"]), actor_role, actor_name)
                    st.success(f"Risiko {row['risk_code']} telah dihapus.")
                    st.rerun()
        else:
            st.info("Tidak ada risiko yang cocok dengan filter yang dipilih.")

    with tab_form:
        mode = st.radio("Mode Formulir:", ["➕ Tambah Risiko Baru", "✏️ Edit Risiko Eksisting"], horizontal=True)
        edit_row = None
        edit_id = None
        if mode == "✏️ Edit Risiko Eksisting" and not risks_df.empty:
            edit_code = st.selectbox(
                "Pilih Risiko yang Akan Diedit:",
                risks_df["risk_code"].tolist(),
                format_func=lambda c: f"{c} — {risks_df[risks_df['risk_code']==c]['title'].values[0]}",
                key="edit_risk_selector",
            )
            edit_row = risks_df[risks_df["risk_code"] == edit_code].iloc[0]
            edit_id = int(edit_row["id"])

        default_cat = str(edit_row["category"]) if edit_row is not None else RISK_CATEGORIES[0]
        default_code = str(edit_row["risk_code"]) if edit_row is not None else db.generate_next_risk_code(default_cat)

        with st.form("risk_upsert_form"):
            fc1, fc2, fc3 = st.columns([1, 1.5, 1.5])
            risk_code = fc1.text_input("Kode Risiko", value=default_code)
            category = fc2.selectbox("Kategori Risiko", RISK_CATEGORIES, index=RISK_CATEGORIES.index(default_cat))
            business_unit = fc3.selectbox(
                "Unit Bisnis",
                BUSINESS_UNITS,
                index=BUSINESS_UNITS.index(str(edit_row["business_unit"])) if edit_row is not None and str(edit_row["business_unit"]) in BUSINESS_UNITS else 0,
            )

            title = st.text_input("Judul Peristiwa Risiko", value=str(edit_row["title"]) if edit_row is not None else "")
            fc4, fc5, fc6 = st.columns(3)
            risk_owner = fc4.text_input("Pemilik Risiko (Risk Owner)", value=str(edit_row["risk_owner"]) if edit_row is not None else "")
            status = fc5.selectbox(
                "Status Risiko",
                ["Aktif", "Dalam Pemantauan", "Terkendali", "Ditutup"],
                index=["Aktif", "Dalam Pemantauan", "Terkendali", "Ditutup"].index(str(edit_row["status"])) if edit_row is not None else 0,
            )
            financial_exposure = fc6.number_input(
                "Estimasi Eksposur Finansial (Rp Juta)",
                min_value=0.0,
                step=100.0,
                value=float(edit_row["financial_exposure_idr"]) if edit_row is not None else 1000.0,
            )

            objective_affected = st.text_input("Sasaran Organisasi Terdampak", value=str(edit_row["objective_affected"]) if edit_row is not None else "")
            event_description = st.text_area("Deskripsi Peristiwa Risiko", value=str(edit_row["event_description"]) if edit_row is not None else "", height=70)

            fa1, fa2 = st.columns(2)
            causes = fa1.text_area("Penyebab / Ancaman (pisahkan dengan ';')", value=str(edit_row["causes"]) if edit_row is not None else "", height=80)
            consequences = fa2.text_area("Konsekuensi / Dampak (pisahkan dengan ';')", value=str(edit_row["consequences"]) if edit_row is not None else "", height=80)

            fb1, fb2 = st.columns(2)
            preventive_controls = fb1.text_area("Kontrol Preventif Eksisting (pisahkan dengan ';')", value=str(edit_row["preventive_controls"]) if edit_row is not None else "", height=80)
            mitigative_controls = fb2.text_area("Kontrol Mitigatif / Pemulihan (pisahkan dengan ';')", value=str(edit_row["mitigative_controls"]) if edit_row is not None else "", height=80)

            st.markdown("##### Penilaian Risiko 5×5 (Probabilitas × Dampak)")
            sc1, sc2, sc3 = st.columns(3)
            with sc1:
                st.caption("🔴 Inherent (Sebelum Kontrol)")
                inh_l = st.slider("Inherent Likelihood (L)", 1, 5, int(edit_row["inherent_l"]) if edit_row is not None else 4)
                inh_i = st.slider("Inherent Impact (I)", 1, 5, int(edit_row["inherent_i"]) if edit_row is not None else 4)
            with sc2:
                st.caption("🔵 Residual (Saat Ini)")
                res_l = st.slider("Residual Likelihood (L)", 1, 5, int(edit_row["residual_l"]) if edit_row is not None else 3)
                res_i = st.slider("Residual Impact (I)", 1, 5, int(edit_row["residual_i"]) if edit_row is not None else 3)
            with sc3:
                st.caption("🟢 Target (Pasca Mitigasi)")
                tgt_l = st.slider("Target Likelihood (L)", 1, 5, int(edit_row["target_l"]) if edit_row is not None else 2)
                tgt_i = st.slider("Target Impact (I)", 1, 5, int(edit_row["target_i"]) if edit_row is not None else 2)

            fo1, fo2 = st.columns(2)
            ctrl_eff_opts = list(CONTROL_EFFECTIVENESS_LEVELS.keys())
            ctrl_eff = fo1.selectbox(
                "Efektivitas Kontrol Eksisting",
                ctrl_eff_opts,
                index=ctrl_eff_opts.index(str(edit_row["control_effectiveness"])) if edit_row is not None and str(edit_row["control_effectiveness"]) in ctrl_eff_opts else 2,
            )
            trt_opts = list(TREATMENT_OPTIONS.keys())
            treatment_option = fo2.selectbox(
                "Opsi Perlakuan ISO 31000",
                trt_opts,
                index=trt_opts.index(str(edit_row["treatment_option"])) if edit_row is not None and str(edit_row["treatment_option"]) in trt_opts else 0,
            )

            all_iso = list(ISO_STANDARDS_CATALOG.keys())
            default_iso = (
                [s for s in all_iso if s in str(edit_row["iso_standards"])]
                if edit_row is not None
                else ["ISO 31000:2018"]
            )
            iso_selected = st.multiselect("Keterkaitan Standar ISO Terintegrasi (IMS)", all_iso, default=default_iso)
            iso_clauses = st.text_input(
                "Referensi Klausul ISO Terkait",
                value=str(edit_row["iso_clauses"]) if edit_row is not None else "ISO 31000 Kl. 6.4–6.5",
            )

            submitted = st.form_submit_button("💾 Simpan Risiko ke Register", type="primary")
            if submitted:
                if not title.strip() or not risk_code.strip():
                    st.error("Kode Risiko dan Judul Peristiwa Risiko wajib diisi.")
                else:
                    iso_str = ", ".join(iso_selected) if iso_selected else "ISO 31000:2018"
                    try:
                        db.upsert_risk(
                            {
                                "risk_code": risk_code,
                                "title": title,
                                "category": category,
                                "business_unit": business_unit,
                                "risk_owner": risk_owner or "Risk Owner Unit",
                                "objective_affected": objective_affected,
                                "causes": causes,
                                "event_description": event_description,
                                "consequences": consequences,
                                "preventive_controls": preventive_controls,
                                "mitigative_controls": mitigative_controls,
                                "control_effectiveness": ctrl_eff,
                                "inherent_l": inh_l,
                                "inherent_i": inh_i,
                                "residual_l": res_l,
                                "residual_i": res_i,
                                "target_l": tgt_l,
                                "target_i": tgt_i,
                                "financial_exposure_idr": financial_exposure,
                                "treatment_option": treatment_option,
                                "iso_standards": iso_str,
                                "iso_clauses": iso_clauses,
                                "status": status,
                                "fmea_severity": int(edit_row["fmea_severity"]) if edit_row is not None else min(10, res_i * 2),
                                "fmea_occurrence": int(edit_row["fmea_occurrence"]) if edit_row is not None else min(10, res_l * 2),
                                "fmea_detection": int(edit_row["fmea_detection"]) if edit_row is not None else 5,
                            },
                            actor_role,
                            actor_name,
                            risk_id=edit_id,
                        )
                        st.success(f"Risiko **{risk_code}** berhasil disimpan ke basis data SQLite.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Gagal menyimpan risiko: {exc}")


# ==============================================================================
# MODUL 4: ANALISIS MENDALAM ISO/IEC 31010 (BOW-TIE & FMEA)
# ==============================================================================
def page_iso31010_analysis() -> None:
    render_hero_header(
        title="Teknik Penilaian Risiko Mendalam (ISO/IEC 31010:2019)",
        subtitle="Analisis jalur skenario & kontrol menggunakan Bow-Tie Diagram serta prioritisasi kuantitatif FMEA (Risk Priority Number).",
    )
    render_clause_banner(
        "ISO/IEC 31010:2019 — Risk Assessment Techniques",
        "Standar pendamping ISO 31000 yang menyediakan teknik terstruktur untuk menganalisis penyebab, efektivitas barrier/kontrol, dan prioritas kegagalan.",
    )

    risks_df = db.get_risks_df()
    if risks_df.empty:
        st.warning("Register risiko masih kosong.")
        return

    t_bt, t_fmea, t_cat = st.tabs(["Analisis Bow-Tie", "Kalkulator dan Pareto FMEA (RPN)", "Katalog Teknik ISO 31010"])

    with t_bt:
        chosen = st.selectbox(
            "Pilih Risiko untuk Visualisasi Bow-Tie:",
            risks_df["risk_code"].tolist(),
            format_func=lambda c: f"{c} — {risks_df[risks_df['risk_code']==c]['title'].values[0]}",
            key="bowtie_risk_pick",
        )
        r_row = risks_df[risks_df["risk_code"] == chosen].iloc[0]
        st.plotly_chart(build_bowtie_figure(r_row), use_container_width=True)

        bc1, bc2, bc3 = st.columns(3)
        bc1.info(f"**Efektivitas Kontrol:** {r_row['control_effectiveness']}\n\n**Inherent → Residual:** {int(r_row['inherent_score'])} → {int(r_row['residual_score'])}")
        bc2.warning(f"**Opsi Perlakuan:** {r_row['treatment_option']}\n\n**Status Appetite:** {r_row['appetite_status']}")
        bc3.success(f"**Integrasi Standar ISO:**\n{r_row['iso_standards']}\n\n**Klausul:** {r_row['iso_clauses']}")

    with t_fmea:
        st.plotly_chart(build_fmea_pareto_chart(risks_df), use_container_width=True)
        st.markdown("#### 🧮 Perbarui Skor FMEA (Severity × Occurrence × Detection)")
        fmea_code = st.selectbox(
            "Pilih Risiko untuk Penilaian FMEA:",
            risks_df["risk_code"].tolist(),
            format_func=lambda c: f"{c} (RPN={int(risks_df[risks_df['risk_code']==c]['fmea_rpn'].values[0])}) — {risks_df[risks_df['risk_code']==c]['title'].values[0]}",
            key="fmea_risk_pick",
        )
        f_row = risks_df[risks_df["risk_code"] == fmea_code].iloc[0]
        with st.form("fmea_update_form"):
            fc1, fc2, fc3, fc4 = st.columns([1, 1, 1, 1])
            sev = fc1.slider("Severity (Keparahan 1–10)", 1, 10, int(f_row["fmea_severity"]))
            occ = fc2.slider("Occurrence (Kekerapan 1–10)", 1, 10, int(f_row["fmea_occurrence"]))
            det = fc3.slider("Detection (Sulit Dideteksi 1–10)", 1, 10, int(f_row["fmea_detection"]))
            rpn_calc = sev * occ * det
            rpn_prio = "KRITIS (Tindakan Segera)" if rpn_calc >= 200 else "TINGGI (Prioritas Mitigasi)" if rpn_calc >= 120 else "TERKENDALI"
            fc4.metric("Skor RPN (S×O×D)", rpn_calc, rpn_prio)
            if st.form_submit_button("💾 Simpan Nilai FMEA", type="primary"):
                db.update_risk_fmea(int(f_row["id"]), sev, occ, det, actor_role, actor_name)
                st.success(f"Nilai FMEA untuk {fmea_code} disimpan (RPN = {rpn_calc}).")
                st.rerun()

        st.dataframe(
            risks_df.sort_values("fmea_rpn", ascending=False)[
                ["risk_code", "title", "category", "fmea_severity", "fmea_occurrence", "fmea_detection", "fmea_rpn", "residual_level"]
            ].rename(
                columns={
                    "risk_code": "Kode",
                    "title": "Risiko",
                    "category": "Kategori",
                    "fmea_severity": "S",
                    "fmea_occurrence": "O",
                    "fmea_detection": "D",
                    "fmea_rpn": "RPN",
                    "residual_level": "Level Matriks",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

    with t_cat:
        st.subheader("Panduan Pemilihan Teknik Penilaian ISO/IEC 31010:2019")
        st.dataframe(pd.DataFrame(ISO31010_TECHNIQUES), use_container_width=True, hide_index=True)


# ==============================================================================
# MODUL 5: PERLAKUAN RISIKO & RENCANA MITIGASI (ISO 31000 KLAUSUL 6.5)
# ==============================================================================
def page_risk_treatment() -> None:
    render_hero_header(
        title="Perlakuan Risiko & Rencana Mitigasi (Action Plan)",
        subtitle="ISO 31000:2018 Klausul 6.5 — Pemilihan opsi perlakuan, penetapan PIC, anggaran, analisis biaya-manfaat (ROSI), dan pelacakan progres.",
    )

    treatments_df = db.get_treatments_df()
    risks_df = db.get_risks_df()

    m1, m2, m3, m4 = st.columns(4)
    total_bud = float(treatments_df["budget_idr_m"].sum()) if not treatments_df.empty else 0.0
    total_red = float(treatments_df["expected_exposure_reduction_idr_m"].sum()) if not treatments_df.empty else 0.0
    net_rosi = ((total_red - total_bud) / total_bud * 100) if total_bud > 0 else 0.0
    done_cnt = int((treatments_df["status"] == "Selesai").sum()) if not treatments_df.empty else 0

    with m1:
        render_kpi_card("Jumlah Rencana Mitigasi", f"{len(treatments_df)} rencana", f"Selesai: {done_cnt} • Terlambat: {summary['overdue_treatments']}", "#0f4c81")
    with m2:
        render_kpi_card("Rata-Rata Progres", fmt_persen(summary["avg_mitigation_pct"]), "Akumulasi seluruh program perlakuan risiko", "#0284c7")
    with m3:
        render_kpi_card("Total Anggaran Mitigasi", fmt_rupiah_juta(total_bud), f"Estimasi penurunan eksposur: {fmt_rupiah_juta(total_red)}", "#059669")
    with m4:
        render_kpi_card("Agregat ROSI (Manfaat/Biaya)", fmt_persen(net_rosi, 1), "Return on Security/Risk Investment", "#7c3aed")

    st.write("")
    if not treatments_df.empty:
        st.plotly_chart(build_treatment_rosi_chart(treatments_df), use_container_width=True)

    tab_list, tab_upd, tab_add = st.tabs(["Daftar Rencana Mitigasi", "Pemutakhiran Progres", "Tambah Rencana Baru"])

    with tab_list:
        st_filter = st.multiselect("Filter Status:", ["Belum Mulai", "Berjalan", "Selesai", "Terlambat"])
        view_t = treatments_df if not st_filter else treatments_df[treatments_df["status"].isin(st_filter)]
        if not view_t.empty:
            st.dataframe(
                view_t[
                    [
                        "action_code",
                        "risk_code",
                        "action_title",
                        "action_type",
                        "pic",
                        "due_date",
                        "budget_idr_m",
                        "expected_exposure_reduction_idr_m",
                        "rosi_pct",
                        "progress_pct",
                        "status",
                        "evidence_notes",
                    ]
                ].rename(
                    columns={
                        "action_code": "Kode Aksi",
                        "risk_code": "Risiko",
                        "action_title": "Rencana Mitigasi",
                        "action_type": "Tipe",
                        "pic": "PIC",
                        "due_date": "Target Tgl",
                        "budget_idr_m": "Anggaran (Jt)",
                        "expected_exposure_reduction_idr_m": "Penurunan Eksposur (Jt)",
                        "rosi_pct": "ROSI (%)",
                        "progress_pct": "Progres (%)",
                        "status": "Status",
                        "evidence_notes": "Bukti / Catatan",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

    with tab_upd:
        if not treatments_df.empty:
            pick_code = st.selectbox(
                "Pilih Rencana Mitigasi:",
                treatments_df["action_code"].tolist(),
                format_func=lambda c: f"{c} ({treatments_df[treatments_df['action_code']==c]['risk_code'].values[0]}) — {treatments_df[treatments_df['action_code']==c]['action_title'].values[0]}",
            )
            t_row = treatments_df[treatments_df["action_code"] == pick_code].iloc[0]
            with st.form("update_trt_form"):
                uc1, uc2 = st.columns(2)
                new_prog = uc1.slider("Progres Penyelesaian (%)", 0, 100, int(t_row["progress_pct"]), step=5)
                status_opts = ["Belum Mulai", "Berjalan", "Selesai", "Terlambat"]
                default_st = "Selesai" if new_prog == 100 else str(t_row["status"])
                new_st = uc2.selectbox("Status Pelaksanaan", status_opts, index=status_opts.index(default_st) if default_st in status_opts else 1)
                new_ev = st.text_area("Bukti Implementasi / Catatan Verifikasi", value=str(t_row["evidence_notes"]))
                c_btn1, c_btn2 = st.columns([3, 1])
                if c_btn1.form_submit_button("💾 Simpan Progres Mitigasi", type="primary"):
                    db.update_treatment_progress(int(t_row["id"]), new_prog, new_st, new_ev, actor_role, actor_name)
                    st.success(f"Progres **{pick_code}** diperbarui menjadi {new_prog}% ({new_st}).")
                    st.rerun()
            if st.button(f"🗑️ Hapus Rencana {pick_code}"):
                db.delete_treatment(int(t_row["id"]), actor_role, actor_name)
                st.warning(f"Rencana {pick_code} dihapus.")
                st.rerun()

    with tab_add:
        if risks_df.empty:
            st.info("Tambahkan risiko terlebih dahulu pada modul Register Risiko.")
        else:
            with st.form("add_trt_form"):
                r_map = {f"{r['risk_code']} — {r['title']}": int(r["id"]) for _, r in risks_df.iterrows()}
                chosen_r = st.selectbox("Tautkan ke Risiko:", list(r_map.keys()))
                a_title = st.text_input("Nama Rencana Aksi / Perlakuan Risiko")
                ac1, ac2, ac3 = st.columns(3)
                a_type = ac1.selectbox("Tipe Kontrol", ["Preventif", "Detektif", "Korektif / Pemulihan", "Transfer"])
                a_pic = ac2.text_input("Penanggung Jawab (PIC)")
                a_due = ac3.date_input("Target Penyelesaian", value=date.today() + timedelta(days=90))
                ac4, ac5, ac6 = st.columns(3)
                a_bud = ac4.number_input("Anggaran Mitigasi (Rp Juta)", min_value=0.0, value=300.0, step=50.0)
                a_red = ac5.number_input("Estimasi Penurunan Eksposur (Rp Juta)", min_value=0.0, value=2000.0, step=100.0)
                a_st = ac6.selectbox("Status Awal", ["Belum Mulai", "Berjalan"])
                a_notes = st.text_area("Deliverable / Bukti Target")
                if st.form_submit_button("➕ Tambahkan Rencana Mitigasi", type="primary"):
                    if a_title.strip() and a_pic.strip():
                        db.add_treatment(
                            {
                                "risk_id": r_map[chosen_r],
                                "action_title": a_title,
                                "action_type": a_type,
                                "pic": a_pic,
                                "due_date": a_due.strftime("%Y-%m-%d"),
                                "budget_idr_m": a_bud,
                                "expected_exposure_reduction_idr_m": a_red,
                                "progress_pct": 10 if a_st == "Berjalan" else 0,
                                "status": a_st,
                                "evidence_notes": a_notes,
                            },
                            actor_role,
                            actor_name,
                        )
                        st.success("Rencana perlakuan risiko berhasil ditambahkan.")
                        st.rerun()
                    else:
                        st.error("Nama rencana aksi dan PIC wajib diisi.")


# ==============================================================================
# MODUL 6: PEMANTAUAN KRI & MANAJEMEN INSIDEN (ISO 31000 KLAUSUL 6.6)
# ==============================================================================
def page_monitoring_incidents() -> None:
    render_hero_header(
        title="Pemantauan KRI (Early Warning) & Manajemen Insiden",
        subtitle="ISO 31000:2018 Klausul 6.6 — Pemantauan indikator peringatan dini berkala serta pencatatan Loss Event & Lessons Learned.",
    )

    kris_df = db.get_kris_df()
    inc_df = db.get_incidents_df()
    risks_df = db.get_risks_df()

    tab_kri, tab_inc = st.tabs(["Indikator Peringatan Dini (KRI)", "Basis Data Insiden (Loss Event)"])

    with tab_kri:
        kc1, kc2, kc3 = st.columns(3)
        with kc1:
            render_kpi_card("Zona Merah (Kritis)", str(summary["kri_red"]), "Memerlukan eskalasi & tindakan segera", "#dc2626")
        with kc2:
            render_kpi_card("Zona Kuning (Waspada)", str(summary["kri_amber"]), "Mendekati ambang toleransi", "#d97706")
        with kc3:
            render_kpi_card("Zona Hijau (Aman)", str(summary["kri_green"]), "Berada dalam ambang batas terkendali", "#16a34a")

        st.write("")
        if not kris_df.empty:
            for _, row in kris_df.iterrows():
                dir_txt = "Lebih rendah lebih baik (↓)" if row["direction"] == "lower_better" else "Lebih tinggi lebih baik (↑)"
                trend_icon = "🟢 Membaik" if row["trend"] == "Membaik" else "🔴 Memburuk" if row["trend"] == "Memburuk" else "⚪ Stabil"
                st.markdown(
                    f"""
                    <div class="risk-detail-box" style="margin-bottom:0.55rem;padding:0.75rem 1rem;">
                        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
                            <div>
                                <strong>{row['kri_code']} — {row['kri_name']}</strong>
                                <span style="color:#64748b;font-size:0.83rem;">({row['risk_code']} • {row['owner']} • {row['frequency']})</span>
                            </div>
                            <div>{kri_badge_html(str(row['kri_status']))} <span style="font-size:0.82rem;font-weight:700;">{trend_icon}</span></div>
                        </div>
                        <div style="margin-top:6px;font-size:0.86rem;color:#334155;">
                            Aktual: <b>{row['current_value']} {row['metric_unit']}</b> (Sebelumnya: {row['previous_value']} {row['metric_unit']}) &nbsp;|&nbsp;
                            Ambang — 🟢 Hijau: {row['green_threshold']} &nbsp; 🟡 Kuning: {row['amber_threshold']} &nbsp; 🔴 Merah: {row['red_threshold']} &nbsp;|&nbsp;
                            <i>{dir_txt}</i> • Diperbarui: {row['last_updated']}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            c_u1, c_u2 = st.columns(2)
            with c_u1:
                with st.expander("🔄 Perbarui Nilai Aktual KRI"):
                    k_pick = st.selectbox(
                        "Pilih KRI:",
                        kris_df["kri_code"].tolist(),
                        format_func=lambda c: f"{c} — {kris_df[kris_df['kri_code']==c]['kri_name'].values[0]}",
                    )
                    k_row = kris_df[kris_df["kri_code"] == k_pick].iloc[0]
                    with st.form("upd_kri_form"):
                        new_val = st.number_input(
                            f"Nilai Terbaru ({k_row['metric_unit']})",
                            value=float(k_row["current_value"]),
                            step=0.1,
                        )
                        if st.form_submit_button("Simpan Pembaruan KRI", type="primary"):
                            db.update_kri_value(int(k_row["id"]), new_val, actor_role, actor_name)
                            st.success(f"Nilai {k_pick} diperbarui menjadi {new_val} {k_row['metric_unit']}.")
                            st.rerun()

            with c_u2:
                with st.expander("➕ Tambah KRI Baru"):
                    if not risks_df.empty:
                        r_map = {f"{r['risk_code']} — {r['title']}": int(r["id"]) for _, r in risks_df.iterrows()}
                        with st.form("add_kri_form"):
                            rk = st.selectbox("Risiko Terkait", list(r_map.keys()))
                            kn = st.text_input("Nama Indikator KRI")
                            ku1, ku2 = st.columns(2)
                            k_unit = ku1.text_input("Satuan", value="%")
                            k_dir = ku2.selectbox("Arah Ideal", ["lower_better", "higher_better"], format_func=lambda x: "Lebih Rendah Lebih Baik" if x == "lower_better" else "Lebih Tinggi Lebih Baik")
                            kt1, kt2, kt3 = st.columns(3)
                            g_t = kt1.number_input("Ambang Hijau", value=5.0)
                            a_t = kt2.number_input("Ambang Kuning", value=10.0)
                            r_t = kt3.number_input("Ambang Merah", value=15.0)
                            kv1, kv2, kv3 = st.columns(3)
                            cur_v = kv1.number_input("Nilai Aktual", value=6.0)
                            k_own = kv2.text_input("Pemilik KRI", value="Risk Champion")
                            k_freq = kv3.selectbox("Frekuensi", ["Mingguan", "Bulanan", "Triwulanan"])
                            if st.form_submit_button("Tambahkan KRI", type="primary"):
                                if kn.strip():
                                    db.add_kri(
                                        {
                                            "risk_id": r_map[rk],
                                            "kri_name": kn,
                                            "metric_unit": k_unit,
                                            "direction": k_dir,
                                            "green_threshold": g_t,
                                            "amber_threshold": a_t,
                                            "red_threshold": r_t,
                                            "current_value": cur_v,
                                            "owner": k_own,
                                            "frequency": k_freq,
                                        },
                                        actor_role,
                                        actor_name,
                                    )
                                    st.success("KRI baru berhasil ditambahkan.")
                                    st.rerun()

    with tab_inc:
        ic1, ic2, ic3 = st.columns(3)
        open_inc = int((inc_df["status"] != "Ditutup").sum()) if not inc_df.empty else 0
        with ic1:
            render_kpi_card("Total Insiden Tercatat", str(summary["total_incidents"]), f"Masih Terbuka/Investigasi: {open_inc}", "#0f4c81")
        with ic2:
            render_kpi_card("Total Kerugian Aktual", fmt_rupiah_juta(summary["total_actual_loss_m"]), "Basis data kejadian kerugian tahun berjalan", "#dc2626")
        with ic3:
            render_kpi_card("Umpan Balik CAPA", f"{summary['total_incidents'] - open_inc} Ditutup", "Selaras ISO 9001/27001/45001 Kl. 10.2", "#059669")

        st.write("")
        if not inc_df.empty:
            st.dataframe(
                inc_df[
                    [
                        "incident_code",
                        "incident_date",
                        "risk_code",
                        "title",
                        "business_unit",
                        "severity",
                        "actual_loss_idr_m",
                        "iso_impacted",
                        "status",
                        "lessons_learned",
                    ]
                ].rename(
                    columns={
                        "incident_code": "Kode Insiden",
                        "incident_date": "Tanggal",
                        "risk_code": "Risiko",
                        "title": "Kejadian Insiden",
                        "business_unit": "Unit",
                        "severity": "Keparahan",
                        "actual_loss_idr_m": "Kerugian (Rp Jt)",
                        "iso_impacted": "Standar ISO Terdampak",
                        "status": "Status",
                        "lessons_learned": "Lessons Learned",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

        col_inc_add, col_inc_upd = st.columns(2)
        with col_inc_add:
            with st.expander("➕ Laporkan Insiden / Near-Miss Baru"):
                with st.form("add_inc_form"):
                    r_opts = {"(Risiko Baru / Belum Dipetakan)": None}
                    for _, r in risks_df.iterrows():
                        r_opts[f"{r['risk_code']} — {r['title']}"] = int(r["id"])
                    r_sel = st.selectbox("Tautkan ke Risiko", list(r_opts.keys()))
                    i_title = st.text_input("Judul Kejadian Insiden / Near-Miss")
                    ii1, ii2, ii3 = st.columns(3)
                    i_date = ii1.date_input("Tanggal Kejadian", value=date.today())
                    i_bu = ii2.selectbox("Unit Bisnis", BUSINESS_UNITS)
                    i_sev = ii3.selectbox("Tingkat Keparahan", ["Rendah", "Sedang", "Tinggi", "Kritis"])
                    i_loss = st.number_input("Estimasi Kerugian Aktual (Rp Juta)", min_value=0.0, value=0.0, step=10.0)
                    i_iso = st.multiselect("Standar ISO Terdampak", list(ISO_STANDARDS_CATALOG.keys()), default=["ISO 31000:2018"])
                    i_rc = st.text_area("Akar Penyebab (Root Cause Analysis)", height=75)
                    i_act = st.text_area("Tindakan Penanganan Segera", height=75)
                    i_ll = st.text_area("Lessons Learned / Tindak Lanjut", height=75)
                    if st.form_submit_button("Simpan Laporan Insiden", type="primary"):
                        if i_title.strip():
                            db.add_incident(
                                {
                                    "risk_id": r_opts[r_sel],
                                    "incident_date": i_date.strftime("%Y-%m-%d"),
                                    "title": i_title,
                                    "business_unit": i_bu,
                                    "severity": i_sev,
                                    "actual_loss_idr_m": i_loss,
                                    "root_cause": i_rc,
                                    "immediate_action": i_act,
                                    "lessons_learned": i_ll,
                                    "iso_impacted": ", ".join(i_iso) if i_iso else "ISO 31000:2018",
                                    "status": "Terbuka",
                                    "reported_by": actor_name,
                                },
                                actor_role,
                                actor_name,
                            )
                            st.success("Insiden berhasil dicatat dalam Loss Event Database.")
                            st.rerun()

        with col_inc_upd:
            if not inc_df.empty:
                with st.expander("🔄 Perbarui Status & Lessons Learned Insiden"):
                    i_pick = st.selectbox(
                        "Pilih Insiden:",
                        inc_df["incident_code"].tolist(),
                        format_func=lambda c: f"{c} — {inc_df[inc_df['incident_code']==c]['title'].values[0]}",
                    )
                    i_row = inc_df[inc_df["incident_code"] == i_pick].iloc[0]
                    with st.form("upd_inc_form"):
                        st_list = ["Terbuka", "Investigasi", "Tindakan Korektif", "Ditutup"]
                        new_i_st = st.selectbox("Status Investigasi", st_list, index=st_list.index(str(i_row["status"])) if str(i_row["status"]) in st_list else 0)
                        new_i_ll = st.text_area("Pembaruan Lessons Learned", value=str(i_row["lessons_learned"]))
                        if st.form_submit_button("Perbarui Status Insiden", type="primary"):
                            db.update_incident_status(int(i_row["id"]), new_i_st, new_i_ll, actor_role, actor_name)
                            st.success(f"Status {i_pick} diperbarui menjadi **{new_i_st}**.")
                            st.rerun()


# ==============================================================================
# MODUL 7: INTEGRASI LINTAS ISO (IMS) & PENILAIAN MATURITAS (KLAUSUL 4 & 5)
# ==============================================================================
def page_ims_maturity() -> None:
    render_hero_header(
        title="Integrasi Lintas Standar ISO (IMS) & Maturitas ISO 31000",
        subtitle="Penyelarasan Harmonized Structure (ISO 31000, 9001, 27001, 45001, 22301) serta Evaluasi Maturitas 8 Prinsip & 6 Kerangka Kerja.",
    )

    tab_ims, tab_hls, tab_mat = st.tabs(
        [
            "Pemetaan Risiko Lintas ISO",
            "Matriks Keselarasan Klausul (HLS)",
            "Penilaian Maturitas ISO 31000",
        ]
    )

    with tab_ims:
        ims_df = db.get_ims_coverage_df()
        risks_df = db.get_risks_df()
        st.plotly_chart(build_ims_coverage_chart(ims_df), use_container_width=True)
        st.dataframe(ims_df, use_container_width=True, hide_index=True)

        st.subheader("Penelusuran Risiko Menurut Standar ISO Terintegrasi")
        pick_std = st.selectbox("Pilih Standar ISO:", list(ISO_STANDARDS_CATALOG.keys()))
        meta = ISO_STANDARDS_CATALOG[pick_std]
        st.info(f"**{pick_std} — {meta['title']}**  \nDomain: *{meta['domain']}*  \nKlausul Kunci: {' • '.join(meta['key_clauses'])}")
        matched = risks_df[risks_df["iso_standards"].str.contains(pick_std, regex=False, na=False)]
        if not matched.empty:
            st.dataframe(
                matched[
                    ["risk_code", "title", "business_unit", "residual_score", "residual_level", "appetite_status", "iso_clauses"]
                ].rename(
                    columns={
                        "risk_code": "Kode",
                        "title": "Risiko",
                        "business_unit": "Unit",
                        "residual_score": "Residual",
                        "residual_level": "Level",
                        "appetite_status": "Appetite",
                        "iso_clauses": "Klausul Terintegrasi",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.warning(f"Belum ada risiko yang dipetakan ke {pick_std}.")

    with tab_hls:
        st.subheader("Matriks Keselarasan Harmonized Structure (Annex SL / HLS)")
        st.caption("Memastikan satu Register Risiko Terpadu dapat memenuhi persyaratan audit sertifikasi lintas 5 standar ISO sekaligus (Combined Assurance).")
        st.dataframe(pd.DataFrame(IMS_HLS_CROSSWALK), use_container_width=True, hide_index=True)

    with tab_mat:
        mat_df = db.get_maturity_df()
        avg_curr = float(mat_df["current_score"].mean())
        avg_targ = float(mat_df["target_score"].mean())
        avg_p = float(mat_df[mat_df["group"].str.contains("Prinsip")]["current_score"].mean())
        avg_f = float(mat_df[mat_df["group"].str.contains("Kerangka")]["current_score"].mean())

        mc1, mc2, mc3, mc4 = st.columns(4)
        with mc1:
            render_kpi_card("Skor Maturitas Keseluruhan", f"{fmt_desimal(avg_curr)} / 5,00", f"Target Korporat: {fmt_desimal(avg_targ)} / 5,00", "#0f4c81")
        with mc2:
            render_kpi_card("8 Prinsip (Klausul 4)", f"{fmt_desimal(avg_p)} / 5,00", "Rata-rata kematangan prinsip", "#0284c7")
        with mc3:
            render_kpi_card("6 Kerangka Kerja (Kl. 5)", f"{fmt_desimal(avg_f)} / 5,00", "Rata-rata kematangan kerangka", "#059669")
        with mc4:
            lvl_int = max(1, min(5, round(avg_curr)))
            render_kpi_card("Klasifikasi Tingkat", f"Tingkat {lvl_int}", MATURITY_LEVEL_LABELS[lvl_int].split("—")[1].strip()[:42], "#7c3aed")

        st.write("")
        rc1, rc2 = st.columns([1.2, 1.0])
        with rc1:
            st.plotly_chart(build_maturity_radar_chart(mat_df), use_container_width=True)
        with rc2:
            st.markdown("##### ✏️ Perbarui Penilaian Dimensi Maturitas")
            dim_pick = st.selectbox(
                "Pilih Dimensi ISO 31000:",
                mat_df["dimension_code"].tolist(),
                format_func=lambda c: f"{c} — {mat_df[mat_df['dimension_code']==c]['name'].values[0]} ({mat_df[mat_df['dimension_code']==c]['current_score'].values[0]}/5)",
            )
            d_row = mat_df[mat_df["dimension_code"] == dim_pick].iloc[0]
            st.caption(f"**{d_row['group']}** — {d_row['desc']}")
            with st.form("upd_maturity_form"):
                ms1, ms2 = st.columns(2)
                c_sc = ms1.slider("Skor Saat Ini (1–5)", 1, 5, int(d_row["current_score"]))
                t_sc = ms2.slider("Skor Target (1–5)", 1, 5, int(d_row["target_score"]))
                ev_txt = st.text_area("Bukti Implementasi (Evidence)", value=str(d_row["evidence"]), height=80)
                imp_txt = st.text_area("Rencana Peningkatan (Improvement Plan)", value=str(d_row["improvement_plan"]), height=80)
                if st.form_submit_button("💾 Simpan Penilaian Maturitas", type="primary"):
                    db.update_maturity(dim_pick, c_sc, t_sc, ev_txt, imp_txt, actor_role, actor_name)
                    st.success(f"Skor maturitas **{dim_pick}** disimpan ({c_sc}/5).")
                    st.rerun()

        st.dataframe(
            mat_df[["dimension_code", "group", "name", "current_score", "target_score", "gap", "evidence", "improvement_plan"]].rename(
                columns={
                    "dimension_code": "Kode",
                    "group": "Kelompok",
                    "name": "Dimensi ISO 31000",
                    "current_score": "Saat Ini",
                    "target_score": "Target",
                    "gap": "Gap",
                    "evidence": "Bukti Implementasi",
                    "improvement_plan": "Rencana Peningkatan",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )


# ==============================================================================
# MODUL 8: LAPORAN, EKSPOR & AUDIT TRAIL (ISO 31000 KLAUSUL 6.7)
# ==============================================================================
def page_reports_audit() -> None:
    render_hero_header(
        title="Pencatatan, Pelaporan Eksekutif & Jejak Audit",
        subtitle="ISO 31000:2018 Klausul 6.7 — Ekspor Workbook Excel Terpadu, Board Risk Report siap cetak, Backup JSON, dan Audit Trail otomatis.",
    )

    tab_exp, tab_preview, tab_audit = st.tabs(
        ["Pusat Ekspor dan Cadangan Data", "Pratinjau Laporan Profil Risiko", "Jejak Audit Otomatis"]
    )

    with tab_exp:
        st.subheader("Unduh Dokumen dan Publikasi Resmi Manajemen Risiko")
        e1, e2, e3 = st.columns(3)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")

        with e1:
            st.markdown("##### 📊 Workbook Excel Terpadu (.xlsx)")
            st.caption("Berisi 7 sheet terformat & berwarna: Ringkasan, Risk Register, Mitigasi, KRI, Insiden, Crosswalk IMS, dan Maturitas.")
            excel_bytes = generate_excel_workbook(db)
            st.download_button(
                "⬇️ Unduh Laporan Excel (.xlsx)",
                data=excel_bytes,
                file_name=f"ISO31000_Integrated_ERM_{timestamp}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True,
            )

        with e2:
            st.markdown("##### 📑 Board Risk Report (.html / PDF Print)")
            st.caption("Laporan eksekutif untuk Dewan Komisaris & Direksi. Buka di browser lalu tekan Ctrl+P untuk simpan PDF.")
            html_report = generate_board_report_html(db)
            st.download_button(
                "⬇️ Unduh Board Report (.html)",
                data=html_report.encode("utf-8"),
                file_name=f"Board_Risk_Report_ISO31000_{timestamp}.html",
                mime="text/html",
                type="primary",
                use_container_width=True,
            )

        with e3:
            st.markdown("##### 💾 Backup Data Lengkap (.json & .csv)")
            st.caption("Backup penuh seluruh tabel SQLite dalam format JSON atau ekspor Register Risiko ke CSV UTF-8.")
            json_str = db.export_full_json()
            st.download_button(
                "⬇️ Unduh Backup JSON",
                data=json_str.encode("utf-8"),
                file_name=f"ERM_ISO31000_Backup_{timestamp}.json",
                mime="application/json",
                use_container_width=True,
            )
            csv_bytes = dataframe_to_csv_bytes(db.get_risks_df())
            st.download_button(
                "⬇️ Unduh Risk Register (.csv)",
                data=csv_bytes,
                file_name=f"Risk_Register_{timestamp}.csv",
                mime="text/csv",
                use_container_width=True,
            )

        st.divider()
        with st.expander("⚙️ Pengaturan Basis Data (Reset ke Data Contoh Korporasi)"):
            st.warning("Tindakan ini akan mengembalikan seluruh data ke dataset contoh awal PT Contoh Korporasi (Simulasi).")
            if st.button("🔄 Reset Basis Data ke Seed Awal"):
                db.reset_to_seed(actor_role, actor_name)
                st.success("Basis data berhasil direset ke kondisi contoh awal.")
                st.rerun()

    with tab_preview:
        st.subheader("Pratinjau Langsung Laporan Dewan Komisaris & Direksi")
        st.components.v1.html(generate_board_report_html(db), height=760, scrolling=True)

    with tab_audit:
        st.subheader("Jejak Audit Aktivitas Sistem (Audit Trail — ISO 31000 Kl. 6.7)")
        logs_df = db.get_audit_logs_df(limit=250)
        st.dataframe(
            logs_df.rename(
                columns={
                    "id": "ID",
                    "timestamp": "Waktu",
                    "actor_role": "Peran",
                    "actor_name": "Pengguna",
                    "module": "Modul",
                    "action": "Aksi",
                    "entity_ref": "Referensi",
                    "details": "Detail Perubahan",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )


# ==============================================================================
# ROUTER
# ==============================================================================
if selected_page == "1. Dashboard Eksekutif":
    page_dashboard()
elif selected_page == "2. Konteks dan Kerangka Kerja":
    page_context_framework()
elif selected_page == "3. Register dan Penilaian Risiko":
    page_risk_register()
elif selected_page == "4. Analisis ISO 31010 (Bow-Tie dan FMEA)":
    page_iso31010_analysis()
elif selected_page == "5. Perlakuan Risiko dan Mitigasi":
    page_risk_treatment()
elif selected_page == "6. Pemantauan KRI dan Insiden":
    page_monitoring_incidents()
elif selected_page == "7. Integrasi Lintas ISO dan Maturitas":
    page_ims_maturity()
elif selected_page == "8. Pelaporan, Ekspor, dan Jejak Audit":
    page_reports_audit()
