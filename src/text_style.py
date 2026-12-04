"""Utilitas pemformatan angka, mata uang, persentase, dan narasi analitis.

Mengacu pada gaya bahasa, diksi, serta kaidah penulisan publikasi resmi
Badan Pusat Statistik (BPS) sebagaimana tercermin dalam *Profil Statistik Kesehatan 2025*
(EYD V, penulisan 'persen' dengan koma desimal, penulisan 'Rp' rapat tanpa spasi,
tanda pisah en-dash '–', serta ragam bahasa Indonesia baku yang objektif dan berbasis data).
"""

from __future__ import annotations

from typing import Any, Dict

import pandas as pd


def fmt_desimal(value: float, decimals: int = 2) -> str:
    """Format angka desimal menggunakan koma (contoh: 1234.5 -> '1.234,50')."""
    formatted = f"{float(value):,.{decimals}f}"
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_persen(value: float, decimals: int = 2) -> str:
    """Format persentase sesuai gaya publikasi BPS (contoh: '28,31 persen')."""
    return f"{fmt_desimal(value, decimals)} persen"


def fmt_rupiah(value: float, decimals: int = 2) -> str:
    """Format nilai mata uang Rupiah tanpa spasi setelah Rp (contoh: 'Rp39.837,00')."""
    return f"Rp{fmt_desimal(value, decimals)}"


def fmt_rupiah_juta(value_juta: float, decimals: int = 2) -> str:
    """Format nominal dalam satuan juta atau miliar Rupiah secara proporsional."""
    val = float(value_juta)
    if val >= 1000.0:
        return f"Rp{fmt_desimal(val / 1000.0, decimals)} miliar"
    return f"Rp{fmt_desimal(val, decimals)} juta"


def build_executive_narrative(
    org: Dict[str, Any],
    summary: Dict[str, Any],
    risks_df: pd.DataFrame,
    kris_df: pd.DataFrame,
    treatments_df: pd.DataFrame,
) -> Dict[str, str]:
    """Menyusun paragraf Ringkasan Eksekutif bergaya publikasi resmi BPS secara dinamis."""
    total_risks = int(summary["total_risks"])
    active_risks = int(summary["active_risks"])
    high_extreme = int(summary["high_extreme"])
    breach = int(summary["appetite_breach"])
    pct_high = (high_extreme / total_risks * 100.0) if total_risks else 0.0
    pct_breach = (breach / total_risks * 100.0) if total_risks else 0.0

    avg_inh = float(summary["avg_inherent"])
    avg_res = float(summary["avg_residual"])
    avg_tgt = float(summary["avg_target"])
    reduction_pct = ((avg_inh - avg_res) / avg_inh * 100.0) if avg_inh > 0 else 0.0

    # Kategori dengan skor residual rata-rata tertinggi
    top_cat_name = "-"
    top_cat_score = 0.0
    if not risks_df.empty:
        cat_agg = risks_df.groupby("category")["residual_score"].mean().sort_values(ascending=False)
        top_cat_name = str(cat_agg.index[0])
        top_cat_score = float(cat_agg.iloc[0])

    # Ringkasan KRI
    total_kris = int(summary["total_kris"])
    kri_red = int(summary["kri_red"])
    kri_amber = int(summary["kri_amber"])
    kri_green = int(summary["kri_green"])
    pct_kri_green = (kri_green / total_kris * 100.0) if total_kris else 0.0

    # Ringkasan Mitigasi
    avg_mit = float(summary["avg_mitigation_pct"])
    overdue = int(summary["overdue_treatments"])
    total_bud = float(summary["total_treatment_budget_m"])
    total_exp = float(summary["total_exposure_idr_m"])
    total_loss = float(summary["total_actual_loss_m"])
    total_inc = int(summary["total_incidents"])
    avg_mat = float(summary["avg_maturity"])

    paragraf_1 = (
        f"Pengelolaan risiko yang tangguh merupakan aset strategis dan fondasi krusial bagi keberlanjutan "
        f"kinerja {org['org_name']}, yang secara langsung berkontribusi terhadap pencapaian sasaran bisnis, "
        f"perlindungan nilai perusahaan, serta pemenuhan kepatuhan regulasi. Profil Manajemen Risiko Terintegrasi "
        f"periode {org['period']} disusun berlandaskan pedoman ISO 31000:2018 serta diselaraskan dengan sistem "
        f"manajemen mutu (ISO 9001:2015), keamanan informasi (ISO/IEC 27001:2022), keselamatan dan kesehatan kerja "
        f"(ISO 45001:2018), dan kelangsungan bisnis (ISO 22301:2019)."
    )

    paragraf_2 = (
        f"Secara umum, berbagai indikator kunci menunjukkan adanya efektivitas pengendalian internal dalam "
        f"menekan eksposur risiko perusahaan. Dari total {total_risks} risiko yang teridentifikasi ({active_risks} risiko "
        f"berstatus aktif), rata-rata skor risiko inheren tercatat sebesar {fmt_desimal(avg_inh)} dan berhasil "
        f"diturunkan sebesar {fmt_persen(reduction_pct)} menjadi {fmt_desimal(avg_res)} pada tingkat risiko residual, "
        f"dengan sasaran penurunan lanjutan menuju skor target sebesar {fmt_desimal(avg_tgt)}. Meskipun demikian, "
        f"tantangan utama masih dihadapi terutama pada {high_extreme} risiko ({fmt_persen(pct_high)}) yang berada "
        f"pada kategori Tinggi hingga Ekstrem, serta {breach} risiko ({fmt_persen(pct_breach)}) yang masih melampaui "
        f"batas selera risiko (Risk Appetite). Jika ditinjau menurut kategori, kelompok risiko {top_cat_name} "
        f"mencatat rata-rata skor residual tertinggi yaitu sebesar {fmt_desimal(top_cat_score)}."
    )

    paragraf_3 = (
        f"Dari sisi pemantauan peringatan dini dan pelaksanaan perlakuan risiko, capaian positif ditunjukkan oleh "
        f"rata-rata progres penyelesaian rencana mitigasi yang mencapai {fmt_persen(avg_mit)} dengan alokasi "
        f"anggaran sebesar {fmt_rupiah_juta(total_bud)} untuk mengendalikan estimasi eksposur finansial sebesar "
        f"{fmt_rupiah_juta(total_exp)}. Sementara itu, berdasarkan hasil pemantauan {total_kris} Key Risk Indicators "
        f"(KRI), sebanyak {kri_green} indikator ({fmt_persen(pct_kri_green)}) berada pada zona Hijau (Aman), "
        f"sedangkan {kri_amber} indikator berada pada zona Kuning (Waspada) dan {kri_red} indikator berada pada "
        f"zona Merah (Kritis) yang memerlukan intervensi segera. Pada periode berjalan, tercatat sebanyak {total_inc} "
        f"kejadian insiden dengan total kerugian aktual sebesar {fmt_rupiah_juta(total_loss)}"
        + (
            f" serta {overdue} program mitigasi yang mengalami keterlambatan jadwal."
            if overdue > 0
            else ", dengan seluruh program mitigasi berjalan sesuai jadwal."
        )
    )

    paragraf_4 = (
        f"Secara keseluruhan, tingkat kematangan (maturitas) penerapan ISO 31000:2018 tercatat pada skor rata-rata "
        f"{fmt_desimal(avg_mat)} dari skala 5,00. Capaian tersebut merefleksikan fondasi tata kelola risiko yang "
        f"semakin terstruktur, namun tetap menegaskan perlunya penguatan upaya preventif, percepatan penyelesaian "
        f"mitigasi prioritas, serta kolaborasi lintas unit kerja berbasis data yang berkelanjutan guna menjaga "
        f"ketahanan dan daya saing organisasi."
    )

    return {
        "pembuka": paragraf_1,
        "profil_risiko": paragraf_2,
        "mitigasi_dan_kri": paragraf_3,
        "penutup": paragraf_4,
    }
