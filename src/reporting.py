"""Modul pelaporan dan ekspor (ISO 31000:2018 Klausul 6.7 — Pencatatan dan Pelaporan).

Mengadopsi gaya bahasa, diksi, dan tata penyajian publikasi resmi Badan Pusat Statistik (BPS)
berdasarkan rujukan *Profil Statistik Kesehatan 2025*:
- Kata Pengantar dan Ringkasan Eksekutif naratif berbasis bukti empiris
- Penulisan angka desimal berkoma, persentase dengan kata 'persen', dan mata uang 'Rp' rapat
- Penomoran tabel resmi (Tabel 1.1, Tabel 1.2, Tabel 1.3) beserta keterangan Sumber
"""

from __future__ import annotations

import html
import io
from datetime import datetime

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src.database import ERMDatabase
from src.text_style import (
    build_executive_narrative,
    fmt_desimal,
    fmt_persen,
    fmt_rupiah_juta,
)


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Konversi DataFrame ke berkas CSV UTF-8 BOM yang kompatibel dengan Microsoft Excel."""
    return df.to_csv(index=False).encode("utf-8-sig")


def _style_sheet_table(ws, df: pd.DataFrame, header_color: str = "0F4C81") -> None:
    header_fill = PatternFill(start_color=header_color, end_color=header_color, fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    thin_side = Side(style="thin", color="CBD5E1")
    border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    level_fills = {
        "Ekstrem": PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid"),
        "Tinggi": PatternFill(start_color="FFEDD5", end_color="FFEDD5", fill_type="solid"),
        "Sedang": PatternFill(start_color="FEF9C3", end_color="FEF9C3", fill_type="solid"),
        "Rendah": PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid"),
        "Merah (Kritis)": PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid"),
        "Kuning (Waspada)": PatternFill(start_color="FEF9C3", end_color="FEF9C3", fill_type="solid"),
        "Hijau (Aman)": PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid"),
        "Melebihi Toleransi": PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid"),
        "Melebihi Appetite": PatternFill(start_color="FFEDD5", end_color="FFEDD5", fill_type="solid"),
        "Dalam Appetite": PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid"),
    }

    headers = list(df.columns)
    for col_idx, col_name in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=str(col_name))
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border

    ws.row_dimensions[1].height = 26

    for row_idx, (_, row) in enumerate(df.iterrows(), start=2):
        for col_idx, col_name in enumerate(headers, start=1):
            val = row[col_name]
            if pd.isna(val):
                val = ""
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = border
            if str(val) in level_fills:
                cell.fill = level_fills[str(val)]
                cell.font = Font(bold=True, size=10)

    for col_idx, col_name in enumerate(headers, start=1):
        max_len = max([len(str(col_name))] + [len(str(v)) for v in df[col_name].astype(str).tolist()[:50]])
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 4, 14), 46)

    ws.freeze_panes = "A2"


def generate_excel_workbook(db: ERMDatabase) -> bytes:
    """Bangun Workbook Excel terintegrasi (.xlsx) dengan 7 lembar kerja berformat resmi."""
    wb = Workbook()
    org = db.get_org_profile()
    summary = db.get_executive_summary()
    risks_df = db.get_risks_df()
    treatments_df = db.get_treatments_df()
    kris_df = db.get_kris_df()
    incidents_df = db.get_incidents_df()
    ims_df = db.get_ims_coverage_df()
    maturity_df = db.get_maturity_df()
    narasi = build_executive_narrative(org, summary, risks_df, kris_df, treatments_df)

    # Sheet 1: Ringkasan Eksekutif
    ws_sum = wb.active
    ws_sum.title = "Ringkasan Eksekutif"
    ws_sum["A1"] = "PROFIL MANAJEMEN RISIKO TERINTEGRASI (BERBASIS ISO 31000:2018 DAN IMS)"
    ws_sum["A1"].font = Font(size=14, bold=True, color="0F4C81")
    ws_sum["A2"] = (
        f"Entitas: {org['org_name']} | Periode: {org['period']} | "
        f"Tanggal Penyusunan: {datetime.now().strftime('%d-%m-%Y %H:%M')}"
    )
    ws_sum["A2"].font = Font(italic=True, color="475569")

    kpi_rows = [
        ("Jumlah Risiko Teridentifikasi", f"{summary['total_risks']} risiko"),
        ("Jumlah Risiko Berstatus Aktif", f"{summary['active_risks']} risiko"),
        ("Risiko Tingkat Tinggi dan Ekstrem (Skor Residual >= 10)", f"{summary['high_extreme']} risiko"),
        ("Risiko Melampaui Batas Selera Risiko (Risk Appetite)", f"{summary['appetite_breach']} risiko"),
        (
            "Rata-Rata Skor Risiko (Inheren → Residual → Target)",
            f"{fmt_desimal(summary['avg_inherent'])} → {fmt_desimal(summary['avg_residual'])} → {fmt_desimal(summary['avg_target'])}",
        ),
        ("Estimasi Total Eksposur Finansial Risiko", fmt_rupiah_juta(summary["total_exposure_idr_m"])),
        ("Rata-Rata Progres Penyelesaian Rencana Perlakuan Risiko", fmt_persen(summary["avg_mitigation_pct"])),
        ("Total Alokasi Anggaran Perlakuan Risiko", fmt_rupiah_juta(summary["total_treatment_budget_m"])),
        (
            "Distribusi Status KRI (Merah / Kuning / Hijau)",
            f"{summary['kri_red']} Merah / {summary['kri_amber']} Kuning / {summary['kri_green']} Hijau",
        ),
        (
            "Total Insiden Tercatat dan Kerugian Aktual",
            f"{summary['total_incidents']} kejadian ({fmt_rupiah_juta(summary['total_actual_loss_m'])})",
        ),
        ("Skor Rata-Rata Maturitas ISO 31000:2018", f"{fmt_desimal(summary['avg_maturity'])} dari skala 5,00"),
    ]
    header_fill = PatternFill(start_color="0F4C81", end_color="0F4C81", fill_type="solid")
    ws_sum["A4"], ws_sum["B4"] = "Indikator Kunci Manajemen Risiko Terintegrasi", "Capaian"
    ws_sum["A4"].fill = header_fill
    ws_sum["B4"].fill = header_fill
    ws_sum["A4"].font = Font(color="FFFFFF", bold=True)
    ws_sum["B4"].font = Font(color="FFFFFF", bold=True)

    for idx, (label, val) in enumerate(kpi_rows, start=5):
        ws_sum.cell(row=idx, column=1, value=label).font = Font(bold=True)
        ws_sum.cell(row=idx, column=2, value=val)

    ws_sum["A17"] = "RINGKASAN EKSEKUTIF"
    ws_sum["A17"].font = Font(size=11, bold=True, color="0F4C81")
    for idx, key in enumerate(["pembuka", "profil_risiko", "mitigasi_dan_kri", "penutup"], start=18):
        ws_sum.merge_cells(start_row=idx, start_column=1, end_row=idx, end_column=2)
        c = ws_sum.cell(row=idx, column=1, value=narasi[key])
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws_sum.row_dimensions[idx].height = 54

    ws_sum.column_dimensions["A"].width = 52
    ws_sum.column_dimensions["B"].width = 44

    # Sheet 2: Register Risiko
    ws_risk = wb.create_sheet("Register Risiko")
    risk_cols = [
        "risk_code", "title", "category", "business_unit", "risk_owner", "status",
        "inherent_l", "inherent_i", "inherent_score", "inherent_level",
        "control_effectiveness", "residual_l", "residual_i", "residual_score", "residual_level",
        "appetite_max", "appetite_status", "target_score", "financial_exposure_idr",
        "fmea_rpn", "treatment_option", "iso_standards", "iso_clauses", "last_reviewed",
    ]
    existing_risk_cols = [c for c in risk_cols if c in risks_df.columns]
    _style_sheet_table(ws_risk, risks_df[existing_risk_cols] if not risks_df.empty else risks_df)

    # Sheet 3: Rencana Perlakuan
    ws_trt = wb.create_sheet("Rencana Perlakuan")
    trt_cols = [
        "action_code", "risk_code", "risk_title", "action_title", "action_type", "pic",
        "due_date", "budget_idr_m", "expected_exposure_reduction_idr_m", "rosi_pct",
        "progress_pct", "status", "evidence_notes",
    ]
    existing_trt_cols = [c for c in trt_cols if c in treatments_df.columns]
    _style_sheet_table(ws_trt, treatments_df[existing_trt_cols] if not treatments_df.empty else treatments_df)

    # Sheet 4: Pemantauan KRI
    ws_kri = wb.create_sheet("Pemantauan KRI")
    kri_cols = [
        "kri_code", "risk_code", "kri_name", "metric_unit", "direction",
        "green_threshold", "amber_threshold", "red_threshold",
        "previous_value", "current_value", "kri_status", "trend", "owner", "frequency", "last_updated",
    ]
    existing_kri_cols = [c for c in kri_cols if c in kris_df.columns]
    _style_sheet_table(ws_kri, kris_df[existing_kri_cols] if not kris_df.empty else kris_df)

    # Sheet 5: Log Insiden
    ws_inc = wb.create_sheet("Log Insiden")
    inc_cols = [
        "incident_code", "incident_date", "risk_code", "title", "business_unit", "severity",
        "actual_loss_idr_m", "root_cause", "immediate_action", "lessons_learned",
        "iso_impacted", "status", "reported_by",
    ]
    existing_inc_cols = [c for c in inc_cols if c in incidents_df.columns]
    _style_sheet_table(ws_inc, incidents_df[existing_inc_cols] if not incidents_df.empty else incidents_df)

    # Sheet 6: Integrasi Lintas ISO (IMS)
    ws_ims = wb.create_sheet("Integrasi Lintas ISO")
    _style_sheet_table(ws_ims, ims_df)

    # Sheet 7: Maturitas ISO 31000
    ws_mat = wb.create_sheet("Maturitas ISO 31000")
    mat_cols = ["dimension_code", "group", "name", "current_score", "target_score", "gap", "evidence", "improvement_plan"]
    _style_sheet_table(ws_mat, maturity_df[mat_cols] if not maturity_df.empty else maturity_df)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def generate_board_report_html(db: ERMDatabase) -> str:
    """Bangun Laporan Profil Risiko Terintegrasi (Board Risk Report) HTML bergaya publikasi resmi BPS."""
    org = db.get_org_profile()
    s = db.get_executive_summary()
    risks = db.get_risks_df()
    treatments = db.get_treatments_df()
    kris = db.get_kris_df()
    ims = db.get_ims_coverage_df()
    narasi = build_executive_narrative(org, s, risks, kris, treatments)

    top_risks_html = ""
    for _, r in risks.head(8).iterrows():
        badge_bg = (
            "#fee2e2" if r["residual_score"] >= 16
            else "#ffedd5" if r["residual_score"] >= 10
            else "#fef9c3" if r["residual_score"] >= 5
            else "#dcfce7"
        )
        top_risks_html += f"""
        <tr>
          <td><strong>{html.escape(str(r['risk_code']))}</strong></td>
          <td>{html.escape(str(r['title']))}<br><small style="color:#64748b;">{html.escape(str(r['iso_standards']))}</small></td>
          <td>{html.escape(str(r['category']))}</td>
          <td style="text-align:center;">{int(r['inherent_score'])}</td>
          <td style="text-align:center;background:{badge_bg};font-weight:700;">{int(r['residual_score'])} ({html.escape(str(r['residual_level']))})</td>
          <td style="text-align:center;">{html.escape(str(r['appetite_status']))}</td>
          <td style="text-align:right;">{html.escape(fmt_rupiah_juta(float(r['financial_exposure_idr'])))}</td>
        </tr>
        """

    kri_alert_html = ""
    alert_kris = kris[kris["kri_status"] != "Hijau (Aman)"] if not kris.empty else kris
    for _, k in alert_kris.iterrows():
        bg = "#fee2e2" if "Merah" in str(k["kri_status"]) else "#fef9c3"
        val_txt = f"{fmt_desimal(float(k['current_value']))} {html.escape(str(k['metric_unit']))}"
        kri_alert_html += f"""
        <tr>
          <td><strong>{html.escape(str(k['kri_code']))}</strong></td>
          <td>{html.escape(str(k['kri_name']))}</td>
          <td>{html.escape(str(k['risk_code']))}</td>
          <td style="text-align:center;">{val_txt}</td>
          <td style="text-align:center;background:{bg};font-weight:700;">{html.escape(str(k['kri_status']))}</td>
          <td style="text-align:center;">{html.escape(str(k['trend']))}</td>
        </tr>
        """
    if not kri_alert_html:
        kri_alert_html = (
            '<tr><td colspan="6" style="text-align:center;color:#059669;">'
            "Seluruh indikator peringatan dini (KRI) berada pada zona Hijau (Aman)."
            "</td></tr>"
        )

    ims_rows_html = ""
    for _, row in ims.iterrows():
        ims_rows_html += f"""
        <tr>
          <td><strong>{html.escape(str(row['Standar ISO']))}</strong></td>
          <td>{html.escape(str(row['Domain']))}</td>
          <td style="text-align:center;">{int(row['Jumlah Risiko'])}</td>
          <td style="text-align:center;">{int(row['Tinggi / Ekstrem'])}</td>
          <td style="text-align:center;">{int(row['Melebihi Appetite'])}</td>
          <td style="text-align:right;">{html.escape(fmt_rupiah_juta(float(row['Eksposur Finansial (Rp Juta)'])))}</td>
        </tr>
        """

    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8" />
<title>Profil Manajemen Risiko Terintegrasi — {html.escape(org['org_name'])}</title>
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #0f172a; margin: 34px; line-height: 1.62; background: #ffffff; }}
  .header {{ border-bottom: 3px solid #0f4c81; padding-bottom: 14px; margin-bottom: 22px; display: flex; justify-content: space-between; align-items: flex-end; }}
  .header h1 {{ margin: 0; font-size: 20px; color: #0f4c81; letter-spacing: 0.2px; }}
  .header p {{ margin: 4px 0 0 0; font-size: 12.5px; color: #475569; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 22px; }}
  .kpi-card {{ background: #f8fafc; border: 1px solid #cbd5e1; border-top: 4px solid #0f4c81; border-radius: 6px; padding: 12px; }}
  .kpi-card .label {{ font-size: 11px; color: #475569; text-transform: uppercase; letter-spacing: 0.4px; font-weight: 700; }}
  .kpi-card .value {{ font-size: 21px; font-weight: 800; color: #0f172a; margin-top: 4px; }}
  .kpi-card .sub {{ font-size: 11px; color: #64748b; margin-top: 2px; }}
  h2 {{ font-size: 15px; color: #0f4c81; border-left: 4px solid #0f4c81; padding-left: 10px; margin-top: 24px; margin-bottom: 10px; }}
  .prose {{ font-size: 13px; text-align: justify; margin: 0 0 11px 0; color: #1e293b; }}
  .table-caption {{ font-size: 12.5px; font-weight: 700; color: #0f172a; margin: 14px 0 6px 0; }}
  .table-source {{ font-size: 11px; font-style: italic; color: #64748b; margin: -8px 0 16px 0; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; margin-bottom: 14px; }}
  th {{ background: #0f4c81; color: #ffffff; text-align: left; padding: 8px; border: 1px solid #cbd5e1; }}
  td {{ padding: 7px 8px; border: 1px solid #cbd5e1; vertical-align: top; }}
  .box-pengantar {{ background: #f8fafc; border: 1px solid #cbd5e1; border-left: 4px solid #0284c7; border-radius: 4px; padding: 12px 15px; margin-bottom: 18px; }}
  .footer {{ margin-top: 28px; padding-top: 12px; border-top: 1px solid #cbd5e1; font-size: 11px; color: #64748b; display: flex; justify-content: space-between; }}
</style>
</head>
<body>
  <div class="header">
    <div>
      <h1>PROFIL MANAJEMEN RISIKO TERINTEGRASI (BOARD RISK REPORT)</h1>
      <p><strong>{html.escape(org['org_name'])}</strong> — {html.escape(org['industry'])}</p>
      <p>Berlandaskan ISO 31000:2018 serta Integrasi ISO 9001:2015, ISO/IEC 27001:2022, ISO 45001:2018, dan ISO 22301:2019</p>
    </div>
    <div style="text-align:right;font-size:12px;">
      <div><strong>Periode:</strong> {html.escape(org['period'])}</div>
      <div><strong>Penanggung Jawab:</strong> {html.escape(org['cro_name'])}</div>
      <div><strong>Tanggal Penyusunan:</strong> {datetime.now().strftime('%d %B %Y')}</div>
    </div>
  </div>

  <div class="box-pengantar">
    <strong style="color:#0f4c81;font-size:13px;">KATA PENGANTAR</strong>
    <p class="prose" style="margin-top:6px;margin-bottom:0;">
      Publikasi Profil Manajemen Risiko Terintegrasi ini disusun guna menyajikan informasi yang akurat, komprehensif,
      dan berkesinambungan mengenai profil risiko perusahaan beserta efektivitas pengendalian internal di seluruh unit kerja.
      Penyajian laporan ini diharapkan dapat memenuhi kebutuhan data bagi Dewan Komisaris, Direksi, serta seluruh pemilik
      risiko dalam mendukung perencanaan strategis, pengawasan tata kelola, dan evaluasi perlakuan risiko secara berkala.
    </p>
  </div>

  <div class="kpi-grid">
    <div class="kpi-card">
      <div class="label">Risiko Aktif</div>
      <div class="value">{s['active_risks']} / {s['total_risks']}</div>
      <div class="sub">Tingkat Tinggi–Ekstrem: {s['high_extreme']} risiko</div>
    </div>
    <div class="kpi-card" style="border-top-color:#dc2626;">
      <div class="label">Melampaui Selera Risiko</div>
      <div class="value" style="color:#dc2626;">{s['appetite_breach']}</div>
      <div class="sub">Rata-rata Residual: {fmt_desimal(s['avg_residual'])} (Inheren: {fmt_desimal(s['avg_inherent'])})</div>
    </div>
    <div class="kpi-card" style="border-top-color:#059669;">
      <div class="label">Progres Mitigasi</div>
      <div class="value" style="color:#059669;">{fmt_persen(s['avg_mitigation_pct'])}</div>
      <div class="sub">Anggaran: {html.escape(fmt_rupiah_juta(s['total_treatment_budget_m']))}</div>
    </div>
    <div class="kpi-card" style="border-top-color:#d97706;">
      <div class="label">Maturitas ISO 31000</div>
      <div class="value">{fmt_desimal(s['avg_maturity'])} / 5,00</div>
      <div class="sub">KRI Peringatan: {s['kri_red']} Merah, {s['kri_amber']} Kuning</div>
    </div>
  </div>

  <h2>RINGKASAN EKSEKUTIF</h2>
  <p class="prose">{html.escape(narasi['pembuka'])}</p>
  <p class="prose">{html.escape(narasi['profil_risiko'])}</p>
  <p class="prose">{html.escape(narasi['mitigasi_dan_kri'])}</p>
  <p class="prose">{html.escape(narasi['penutup'])}</p>

  <h2>1. Profil Risiko Prioritas Korporat Menurut Skor Residual</h2>
  <p class="prose">
    Tabel 1.1 menyajikan daftar risiko prioritas dengan tingkat eksposur residual tertinggi pada periode berjalan.
    Secara umum, risiko yang berkaitan dengan keamanan siber, disrupsi rantai pasok, serta transformasi digital
    menempati urutan teratas dan memerlukan penguatan kontrol preventif maupun mitigatif secara terpadu.
  </p>
  <div class="table-caption">Tabel 1.1 Daftar Risiko Prioritas Menurut Kategori, Skor Residual, dan Estimasi Eksposur Finansial, 2026</div>
  <table>
    <thead>
      <tr>
        <th style="width:11%;">Kode</th>
        <th style="width:33%;">Peristiwa Risiko dan Standar ISO</th>
        <th style="width:13%;">Kategori</th>
        <th style="width:8%;text-align:center;">Inheren</th>
        <th style="width:13%;text-align:center;">Residual</th>
        <th style="width:12%;text-align:center;">Status Selera</th>
        <th style="width:10%;text-align:right;">Eksposur</th>
      </tr>
    </thead>
    <tbody>{top_risks_html}</tbody>
  </table>
  <div class="table-source">Sumber: Sistem Manajemen Risiko Terintegrasi ({html.escape(org['org_name'])}), 2026</div>

  <h2>2. Pemantauan Indikator Peringatan Dini (Key Risk Indicators)</h2>
  <p class="prose">
    Pemantauan Key Risk Indicators (KRI) berperan sebagai instrumen deteksi dini terhadap pergeseran tren eksposur
    sebelum risiko berkembang menjadi insiden aktual. Tabel 1.2 merangkum indikator yang berada pada zona Kuning
    (Waspada) dan zona Merah (Kritis) guna menjadi fokus tindak lanjut unit terkait.
  </p>
  <div class="table-caption">Tabel 1.2 Daftar Indikator Peringatan Dini (KRI) Zona Waspada dan Kritis Menurut Risiko Terkait, 2026</div>
  <table>
    <thead>
      <tr>
        <th style="width:10%;">Kode KRI</th>
        <th style="width:38%;">Nama Indikator</th>
        <th style="width:13%;">Risiko Terkait</th>
        <th style="width:13%;text-align:center;">Nilai Aktual</th>
        <th style="width:15%;text-align:center;">Status</th>
        <th style="width:11%;text-align:center;">Tren</th>
      </tr>
    </thead>
    <tbody>{kri_alert_html}</tbody>
  </table>
  <div class="table-source">Sumber: Sistem Manajemen Risiko Terintegrasi ({html.escape(org['org_name'])}), 2026</div>

  <h2>3. Sebaran Integrasi Lintas Standar ISO (Integrated Management System)</h2>
  <p class="prose">
    Penyelarasan proses manajemen risiko terhadap kerangka Harmonized Structure (HLS) memungkinkan satu register
    risiko terpadu memenuhi kebutuhan pengendalian mutu, keamanan informasi, keselamatan kerja, dan kelangsungan bisnis
    secara simultan sebagaimana dirangkum pada Tabel 1.3.
  </p>
  <div class="table-caption">Tabel 1.3 Cakupan Pemetaan Risiko Menurut Standar ISO Terintegrasi (IMS), 2026</div>
  <table>
    <thead>
      <tr>
        <th>Standar ISO</th>
        <th>Domain Tata Kelola</th>
        <th style="text-align:center;">Jumlah Risiko</th>
        <th style="text-align:center;">Tinggi–Ekstrem</th>
        <th style="text-align:center;">Melampaui Selera</th>
        <th style="text-align:right;">Estimasi Eksposur</th>
      </tr>
    </thead>
    <tbody>{ims_rows_html}</tbody>
  </table>
  <div class="table-source">Sumber: Sistem Manajemen Risiko Terintegrasi ({html.escape(org['org_name'])}), 2026</div>

  <div class="footer">
    <div>Dokumen Tata Kelola Korporat — Sistem Manajemen Risiko Terintegrasi ISO 31000:2018</div>
    <div>Mengacu pada ISO 31000:2018 Klausul 6.7 (Pencatatan dan Pelaporan)</div>
  </div>
</body>
</html>
"""
