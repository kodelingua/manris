"""Referensi standar ISO 31000:2018, ISO/IEC 31010, dan Integrasi Lintas Standar (IMS).

Mencakup:
- 8 Prinsip ISO 31000:2018 (Klausul 4)
- 6 Komponen Kerangka Kerja ISO 31000:2018 (Klausul 5)
- Kriteria Risiko 5x5 (Probabilitas & Dampak Multi-Dimensi)
- Pemetaan Tingkat Risiko & Risk Appetite
- Integrasi Lintas Standar: ISO 31000:2018, ISO 9001:2015, ISO/IEC 27001:2022,
  ISO 45001:2018, dan ISO 22301:2019 (High-Level Structure / Harmonized Structure)
- Katalog Teknik Penilaian Risiko ISO/IEC 31010:2019
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

RISK_CATEGORIES: List[str] = [
    "Strategis",
    "Operasional",
    "Keuangan",
    "Kepatuhan & Hukum",
    "TI & Keamanan Siber",
    "Reputasi & ESG",
]

BUSINESS_UNITS: List[str] = [
    "Korporat & Strategi",
    "Operasi & Rantai Pasok",
    "Keuangan & Tresuri",
    "Teknologi Informasi & Siber",
    "Hukum, Kepatuhan & GCG",
    "SDM, K3 & Umum",
    "Komersial & Pemasaran",
]

TREATMENT_OPTIONS: Dict[str, str] = {
    "Kurangi (Mitigate/Reduce)": "Menurunkan probabilitas kejadian dan/atau besaran dampak melalui kontrol atau proyek mitigasi.",
    "Hindari (Avoid)": "Menghentikan atau tidak memulai aktivitas yang memunculkan risiko melebihi toleransi.",
    "Alihkan (Share/Transfer)": "Berbagi risiko dengan pihak ketiga melalui asuransi, kontrak SLA, hedging, atau outsourcing.",
    "Terima (Accept/Retain)": "Mempertahankan risiko berdasarkan keputusan sadar karena berada dalam batas risk appetite.",
    "Ambil Peluang (Exploit)": "Meningkatkan atau mengambil risiko terukur secara sengaja untuk menangkap peluang bisnis strategis.",
}

CONTROL_EFFECTIVENESS_LEVELS: Dict[str, Dict[str, object]] = {
    "Sangat Efektif": {"score": 5, "reduction_hint": "Kontrol terotomatisasi/teruji berkala, beroperasi konsisten >95%."},
    "Efektif": {"score": 4, "reduction_hint": "Kontrol terdokumentasi dan dijalankan konsisten dengan deviasi minor."},
    "Cukup Efektif": {"score": 3, "reduction_hint": "Kontrol berjalan namun bergantung pada kepatuhan manual atau belum merata."},
    "Kurang Efektif": {"score": 2, "reduction_hint": "Kontrol parsial, sering terlewati, atau belum diuji secara independen."},
    "Tidak Efektif": {"score": 1, "reduction_hint": "Belum ada kontrol memadai atau kontrol gagal mencegah kejadian sebelumnya."},
}

# Skala Probabilitas (Likelihood) 1 - 5
LIKELIHOOD_SCALE: Dict[int, Dict[str, str]] = {
    1: {
        "label": "Sangat Jarang",
        "code": "L1",
        "probability": "Kurang dari 5,00 persen per tahun",
        "frequency": "Hanya terjadi pada kondisi luar biasa (lebih dari 10 tahun sekali)",
    },
    2: {
        "label": "Jarang",
        "code": "L2",
        "probability": "5,00–20,00 persen per tahun",
        "frequency": "Dapat terjadi sesekali dalam kurun waktu 5–10 tahun",
    },
    3: {
        "label": "Mungkin Terjadi",
        "code": "L3",
        "probability": "20,01–50,00 persen per tahun",
        "frequency": "Berpotensi terjadi dalam siklus operasional normal (2–5 tahun sekali)",
    },
    4: {
        "label": "Sering",
        "code": "L4",
        "probability": "50,01–80,00 persen per tahun",
        "frequency": "Kecenderungan besar terjadi minimal satu kali setiap tahun",
    },
    5: {
        "label": "Hampir Pasti",
        "code": "L5",
        "probability": "Lebih dari 80,00 persen per tahun",
        "frequency": "Diperkirakan terjadi secara berulang dalam satu tahun berjalan",
    },
}

# Skala Dampak (Impact / Consequence) 1–5 Multi-Dimensi
IMPACT_SCALE: Dict[int, Dict[str, str]] = {
    1: {
        "label": "Tidak Signifikan",
        "code": "I1",
        "financial": "Kurang dari Rp250,00 juta (di bawah 0,10 persen EBITDA)",
        "operational": "Gangguan minor kurang dari 4 jam tanpa memengaruhi layanan pelanggan",
        "compliance": "Temuan administratif internal bersifat ringan",
        "reputation": "Keluhan terbatas dan dapat diselesaikan pada tingkat unit kerja",
        "hse": "Penanganan P3K ringan tanpa kehilangan jam kerja (nihil LTI)",
    },
    2: {
        "label": "Minor",
        "code": "I2",
        "financial": "Rp250,00 juta–Rp1,00 miliar (0,10–0,50 persen EBITDA)",
        "operational": "Gangguan layanan 4–12 jam pada fungsi operasional non-kritis",
        "compliance": "Teguran tertulis otoritas atau temuan minor audit sertifikasi ISO",
        "reputation": "Sentimen negatif terbatas pada media lokal atau kanal daring",
        "hse": "Penanganan medis ringan dengan pemulihan penuh kurang dari 3 hari",
    },
    3: {
        "label": "Moderat",
        "code": "I3",
        "financial": "Rp1,01 miliar–Rp5,00 miliar (0,51–2,00 persen EBITDA)",
        "operational": "Gangguan proses inti selama 12–48 jam yang memerlukan aktivasi BCP parsial",
        "compliance": "Denda administratif atau temuan mayor pada audit sertifikasi",
        "reputation": "Pemberitaan media nasional sementara dengan kehilangan pelanggan di bawah 3,00 persen",
        "hse": "Cedera kehilangan waktu kerja (LTI) tanpa menimbulkan cacat permanen",
    },
    4: {
        "label": "Signifikan / Mayor",
        "code": "I4",
        "financial": "Rp5,01 miliar–Rp20,00 miliar (2,01–5,00 persen EBITDA)",
        "operational": "Penghentian operasi kritikal selama 2–7 hari dengan aktivasi penuh BCP/DRP",
        "compliance": "Sanksi berat regulator, gugatan hukum, atau pembekuan sertifikasi",
        "reputation": "Krisis kepercayaan publik berskala nasional dengan penurunan pelanggan 3,00–10,00 persen",
        "hse": "Cedera berat, cacat permanen, atau perawatan inap pada lebih dari satu pekerja",
    },
    5: {
        "label": "Katastrofik",
        "code": "I5",
        "financial": "Lebih dari Rp20,00 miliar (melebihi 5,00 persen EBITDA)",
        "operational": "Kelumpuhan operasional lebih dari 7 hari yang mengancam kelangsungan usaha",
        "compliance": "Pencabutan izin usaha atau tuntutan pidana korporasi",
        "reputation": "Kerusakan citra merek secara permanen dan penurunan nilai perusahaan signifikan",
        "hse": "Korban jiwa (fatalitas) atau pencemaran lingkungan berskala luas",
    },
}


@dataclass(frozen=True)
class RiskLevelMeta:
    level: str
    color: str
    bg_color: str
    text_color: str
    min_score: int
    max_score: int
    escalation: str
    review_cycle: str


RISK_LEVELS: List[RiskLevelMeta] = [
    RiskLevelMeta(
        level="Rendah",
        color="#16a34a",
        bg_color="#dcfce7",
        text_color="#166534",
        min_score=1,
        max_score=4,
        escalation="Manajer Unit / Risk Owner",
        review_cycle="Tahunan / Semesteran",
    ),
    RiskLevelMeta(
        level="Sedang",
        color="#ca8a04",
        bg_color="#fef9c3",
        text_color="#854d0e",
        min_score=5,
        max_score=9,
        escalation="Kepala Divisi & Risk Champion",
        review_cycle="Triwulanan",
    ),
    RiskLevelMeta(
        level="Tinggi",
        color="#ea580c",
        bg_color="#ffedd5",
        text_color="#9a3412",
        min_score=10,
        max_score=15,
        escalation="Chief Risk Officer (CRO) & Direksi",
        review_cycle="Bulanan",
    ),
    RiskLevelMeta(
        level="Ekstrem",
        color="#dc2626",
        bg_color="#fee2e2",
        text_color="#991b1b",
        min_score=16,
        max_score=25,
        escalation="Direksi & Komite Pemantau Risiko (Dewan Komisaris)",
        review_cycle="Mingguan / Real-time",
    ),
]


def classify_risk_score(score: int) -> RiskLevelMeta:
    """Klasifikasikan skor 1..25 menjadi Rendah / Sedang / Tinggi / Ekstrem."""
    clamped = max(1, min(25, int(score)))
    for meta in RISK_LEVELS:
        if meta.min_score <= clamped <= meta.max_score:
            return meta
    return RISK_LEVELS[-1]


def score_to_level_name(score: int) -> str:
    return classify_risk_score(score).level


# Integrasi Lintas Standar ISO (IMS - Integrated Management System)
ISO_STANDARDS_CATALOG: Dict[str, Dict[str, object]] = {
    "ISO 31000:2018": {
        "short_name": "ISO 31000",
        "title": "Manajemen Risiko — Pedoman (Enterprise Risk Management)",
        "domain": "Tata Kelola & ERM Korporat",
        "color": "#0f4c81",
        "key_clauses": [
            "Kl. 4: Prinsip Manajemen Risiko",
            "Kl. 5: Kerangka Kerja (Kepemimpinan & Komitmen)",
            "Kl. 6.2: Komunikasi & Konsultasi",
            "Kl. 6.3: Lingkup, Konteks & Kriteria",
            "Kl. 6.4: Penilaian Risiko (Identifikasi, Analisis, Evaluasi)",
            "Kl. 6.5: Perlakuan Risiko",
            "Kl. 6.6: Pemantauan & Tinjauan",
            "Kl. 6.7: Pencatatan & Pelaporan",
        ],
    },
    "ISO 9001:2015": {
        "short_name": "ISO 9001",
        "title": "Sistem Manajemen Mutu (Quality Management System)",
        "domain": "Mutu Produk, Layanan & Kepuasan Pelanggan",
        "color": "#0284c7",
        "key_clauses": [
            "Kl. 4.1–4.2: Konteks Organisasi & Pihak Berkepentingan",
            "Kl. 6.1: Tindakan Mengatasi Risiko & Peluang (Risk-Based Thinking)",
            "Kl. 8.4: Pengendalian Penyedia Eksternal / Pemasok",
            "Kl. 8.7: Pengendalian Ketidaksesuaian Output",
            "Kl. 10.2: Ketidaksesuaian & Tindakan Korektif",
        ],
    },
    "ISO/IEC 27001:2022": {
        "short_name": "ISO 27001",
        "title": "Sistem Manajemen Keamanan Informasi (ISMS)",
        "domain": "Keamanan Siber, Privasi Data & Aset Informasi",
        "color": "#7c3aed",
        "key_clauses": [
            "Kl. 6.1.2: Penilaian Risiko Keamanan Informasi",
            "Kl. 6.1.3: Perlakuan Risiko Keamanan Informasi & SoA",
            "Kl. 8.2–8.3: Pelaksanaan Penilaian & Perlakuan Risiko",
            "Annex A.5: Kontrol Organisasional",
            "Annex A.8: Kontrol Teknologi & Keamanan Siber",
        ],
    },
    "ISO 45001:2018": {
        "short_name": "ISO 45001",
        "title": "Sistem Manajemen Keselamatan & Kesehatan Kerja (K3 / OH&S)",
        "domain": "Keselamatan Kerja, Bahaya Operasional & Kesejahteraan SDM",
        "color": "#d97706",
        "key_clauses": [
            "Kl. 6.1.2.1: Identifikasi Bahaya (Hazard Identification)",
            "Kl. 6.1.2.2: Penilaian Risiko K3 & Peluang K3",
            "Kl. 8.1.2: Hierarki Pengendalian (Eliminasi–APD)",
            "Kl. 8.2: Kesiapsiagaan & Tanggap Darurat",
            "Kl. 10.2: Insiden, Ketidaksesuaian & Tindakan Korektif",
        ],
    },
    "ISO 22301:2019": {
        "short_name": "ISO 22301",
        "title": "Sistem Manajemen Kelangsungan Bisnis (BCMS)",
        "domain": "Ketahanan Operasional, Pemulihan Bencana (BCP/DRP)",
        "color": "#059669",
        "key_clauses": [
            "Kl. 6.1: Risiko & Peluang Kelangsungan Bisnis",
            "Kl. 8.2.2: Business Impact Analysis (BIA — RTO/RPO)",
            "Kl. 8.2.3: Penilaian Risiko Gangguan (Disruption Risk)",
            "Kl. 8.3–8.4: Strategi & Rencana Kelangsungan Bisnis (BCP)",
            "Kl. 8.5: Program Latihan & Pengujian (BCM Drill)",
        ],
    },
}

# Matriks Keselarasan Harmonized Structure (HLS / Annex SL) Lintas ISO
IMS_HLS_CROSSWALK: List[Dict[str, str]] = [
    {
        "Tema Integrasi (HLS)": "Konteks & Pemangku Kepentingan",
        "ISO 31000:2018": "Kl. 5.4.1 & 6.3 (Konteks Internal/Eksternal)",
        "ISO 9001:2015": "Kl. 4.1 & 4.2 (Konteks & Pihak Berkepentingan)",
        "ISO/IEC 27001:2022": "Kl. 4.1 & 4.2 (Konteks ISMS)",
        "ISO 45001:2018": "Kl. 4.1 & 4.2 (Konteks & Kebutuhan Pekerja)",
        "ISO 22301:2019": "Kl. 4.1 & 4.2 (Konteks Ketahanan Bisnis)",
    },
    {
        "Tema Integrasi (HLS)": "Kepemimpinan, Kebijakan & Risk Appetite",
        "ISO 31000:2018": "Kl. 5.2 (Kepemimpinan & Komitmen)",
        "ISO 9001:2015": "Kl. 5.1–5.3 (Kepemimpinan & Kebijakan Mutu)",
        "ISO/IEC 27001:2022": "Kl. 5.1–5.3 (Kebijakan Keamanan Informasi)",
        "ISO 45001:2018": "Kl. 5.1–5.4 (Kepemimpinan & Partisipasi Pekerja)",
        "ISO 22301:2019": "Kl. 5.1–5.3 (Kebijakan Kelangsungan Bisnis)",
    },
    {
        "Tema Integrasi (HLS)": "Identifikasi & Penilaian Risiko",
        "ISO 31000:2018": "Kl. 6.4 (Identifikasi, Analisis, Evaluasi)",
        "ISO 9001:2015": "Kl. 6.1 (Risiko & Peluang Mutu)",
        "ISO/IEC 27001:2022": "Kl. 6.1.2 & 8.2 (Risk Assessment ISMS)",
        "ISO 45001:2018": "Kl. 6.1.2 (HIRADC / Bahaya & Risiko K3)",
        "ISO 22301:2019": "Kl. 6.1 & 8.2 (BIA & Disruption Risk)",
    },
    {
        "Tema Integrasi (HLS)": "Perlakuan Risiko & Kontrol Operasional",
        "ISO 31000:2018": "Kl. 6.5 (Opsi & Rencana Perlakuan Risiko)",
        "ISO 9001:2015": "Kl. 6.1.2 & 8.1–8.7 (Pengendalian Proses)",
        "ISO/IEC 27001:2022": "Kl. 6.1.3, 8.3 & Annex A (SoA & Kontrol)",
        "ISO 45001:2018": "Kl. 8.1.2 & 8.2 (Hierarki Kontrol & Darurat)",
        "ISO 22301:2019": "Kl. 8.3 & 8.4 (Strategi & Prosedur BCP/DRP)",
    },
    {
        "Tema Integrasi (HLS)": "Pemantauan, KRI, Audit & Tinjauan",
        "ISO 31000:2018": "Kl. 6.6 (Pemantauan & Tinjauan)",
        "ISO 9001:2015": "Kl. 9.1–9.3 (Evaluasi Kinerja & Audit)",
        "ISO/IEC 27001:2022": "Kl. 9.1–9.3 (Monitoring ISMS & Audit)",
        "ISO 45001:2018": "Kl. 9.1–9.3 (Pemantauan K3 & Tinjauan)",
        "ISO 22301:2019": "Kl. 8.5 & 9.1–9.3 (Latihan BCM & Audit)",
    },
    {
        "Tema Integrasi (HLS)": "Insiden, Perbaikan & Pelaporan",
        "ISO 31000:2018": "Kl. 5.7 & 6.7 (Perbaikan & Pelaporan)",
        "ISO 9001:2015": "Kl. 10.2–10.3 (CAPA & Perbaikan Berkelanjutan)",
        "ISO/IEC 27001:2022": "Kl. 10.1–10.2 & A.5.24 (Manajemen Insiden)",
        "ISO 45001:2018": "Kl. 10.2–10.3 (Investigasi Insiden K3)",
        "ISO 22301:2019": "Kl. 10.1–10.2 (Post-Incident Review)",
    },
]

# Dimensi Maturitas ISO 31000:2018 (8 Prinsip + 6 Kerangka Kerja)
ISO31000_MATURITY_DIMENSIONS: List[Dict[str, str]] = [
    {"code": "P1", "group": "Prinsip (Kl. 4)", "name": "Terintegrasi (Integrated)", "desc": "Manajemen risiko melekat di seluruh proses bisnis dan pengambilan keputusan organisasi."},
    {"code": "P2", "group": "Prinsip (Kl. 4)", "name": "Terstruktur & Komprehensif", "desc": "Pendekatan sistematis menghasilkan keluaran yang konsisten dan dapat dibandingkan."},
    {"code": "P3", "group": "Prinsip (Kl. 4)", "name": "Disesuaikan (Customized)", "desc": "Kerangka kerja dan kriteria selaras dengan konteks internal/eksternal serta sasaran organisasi."},
    {"code": "P4", "group": "Prinsip (Kl. 4)", "name": "Inklusif (Inclusive)", "desc": "Keterlibatan pemangku kepentingan yang tepat waktu meningkatkan kesadaran dan objektivitas."},
    {"code": "P5", "group": "Prinsip (Kl. 4)", "name": "Dinamis (Dynamic)", "desc": "Mampu mengantisipasi, mendeteksi, dan merespons perubahan konteks dan risiko baru secara cepat."},
    {"code": "P6", "group": "Prinsip (Kl. 4)", "name": "Informasi Terbaik Tersedia", "desc": "Penilaian didukung data historis, KRI, ekspektasi masa depan, serta keterbatasan yang transparan."},
    {"code": "P7", "group": "Prinsip (Kl. 4)", "name": "Faktor Manusia & Budaya", "desc": "Budaya sadar risiko (risk culture) dan perilaku SDM diperhitungkan pada setiap tahapan."},
    {"code": "P8", "group": "Prinsip (Kl. 4)", "name": "Perbaikan Berkelanjutan", "desc": "Pembelajaran dari insiden, audit, dan tinjauan meningkatkan efektivitas secara terus-menerus."},
    {"code": "F1", "group": "Kerangka Kerja (Kl. 5)", "name": "Kepemimpinan & Komitmen (5.2)", "desc": "Dukungan nyata Direksi & Komisaris dalam kebijakan, sumber daya, dan risk appetite."},
    {"code": "F2", "group": "Kerangka Kerja (Kl. 5)", "name": "Integrasi Tata Kelola (5.3)", "desc": "Penyelarasan ERM dengan GCG, perencanaan strategis, anggaran, dan sistem ISO lain."},
    {"code": "F3", "group": "Kerangka Kerja (Kl. 5)", "name": "Desain Kerangka Kerja (5.4)", "desc": "Kejelasan peran Three Lines Model, akuntabilitas Risk Owner, dan infrastruktur sistem."},
    {"code": "F4", "group": "Kerangka Kerja (Kl. 5)", "name": "Implementasi (5.5)", "desc": "Pelaksanaan proses penilaian dan perlakuan risiko secara konsisten di seluruh unit kerja."},
    {"code": "F5", "group": "Kerangka Kerja (Kl. 5)", "name": "Evaluasi Efektivitas (5.6)", "desc": "Pengukuran berkala kinerja kerangka kerja terhadap sasaran dan indikator KRI."},
    {"code": "F6", "group": "Kerangka Kerja (Kl. 5)", "name": "Perbaikan & Adaptasi (5.7)", "desc": "Pembaruan berkala atas kebijakan, metodologi, dan kapabilitas ERM mengikuti perubahan."},
]

MATURITY_LEVEL_LABELS: Dict[int, str] = {
    1: "Level 1 — Ad-Hoc / Inisial (Reaktif, belum terdokumentasi)",
    2: "Level 2 — Terkelola Dasar (Prosedur parsial per silo/unit)",
    3: "Level 3 — Terdefinisi & Terstandar (Selaras ISO 31000 di tingkat korporat)",
    4: "Level 4 — Terukur & Terintegrasi (KRI kuantitatif & terhubung lintas ISO)",
    5: "Level 5 — Optimal & Adaptif (Prediktif, budaya risiko matang, penciptaan nilai)",
}

# Katalog Teknik Penilaian Risiko ISO/IEC 31010:2019
ISO31010_TECHNIQUES: List[Dict[str, str]] = [
    {
        "Teknik": "Consequence / Likelihood Matrix (Matriks 5×5)",
        "Tahap": "Analisis & Evaluasi",
        "Kompleksitas": "Rendah – Sedang",
        "Standar Cocok": "ISO 31000, ISO 9001, ISO 27001, ISO 45001, ISO 22301",
        "Kegunaan Utama": "Pemeringkatan risiko secara cepat untuk menentukan prioritas perlakuan dan batas risk appetite.",
    },
    {
        "Teknik": "Bow-Tie Analysis",
        "Tahap": "Analisis Kontrol & Skenario",
        "Kompleksitas": "Sedang",
        "Standar Cocok": "ISO 31000, ISO 45001, ISO 27001, ISO 22301",
        "Kegunaan Utama": "Memetakan jalur ancaman → kontrol preventif → peristiwa puncak → kontrol mitigatif → konsekuensi.",
    },
    {
        "Teknik": "FMEA / FMECA (Failure Mode & Effects Analysis)",
        "Tahap": "Identifikasi & Analisis Kuantitatif",
        "Kompleksitas": "Sedang",
        "Standar Cocok": "ISO 9001, ISO 45001, ISO 27001",
        "Kegunaan Utama": "Menghitung Risk Priority Number (RPN = Severity × Occurrence × Detection) untuk kegagalan proses/sistem.",
    },
    {
        "Teknik": "Business Impact Analysis (BIA)",
        "Tahap": "Analisis Dampak Gangguan",
        "Kompleksitas": "Sedang",
        "Standar Cocok": "ISO 22301, ISO 27001",
        "Kegunaan Utama": "Menetapkan proses kritikal, Maximum Tolerable Period of Disruption (MTPD), RTO, dan RPO.",
    },
    {
        "Teknik": "Root Cause Analysis (RCA / 5-Whys / Fishbone)",
        "Tahap": "Investigasi Insiden & Evaluasi",
        "Kompleksitas": "Rendah – Sedang",
        "Standar Cocok": "ISO 31000, ISO 9001, ISO 45001",
        "Kegunaan Utama": "Menemukan akar penyebab sistemik di balik insiden atau kegagalan kontrol agar tidak berulang.",
    },
    {
        "Teknik": "Cost-Benefit Analysis (CBA / ROSI)",
        "Tahap": "Evaluasi Opsi Perlakuan",
        "Kompleksitas": "Sedang – Tinggi",
        "Standar Cocok": "ISO 31000, ISO 27001",
        "Kegunaan Utama": "Membandingkan biaya investasi mitigasi terhadap nilai pengurangan eksposur kerugian finansial.",
    },
    {
        "Teknik": "SWOT & PESTLE Analysis",
        "Tahap": "Penetapan Konteks (Kl. 6.3)",
        "Kompleksitas": "Rendah",
        "Standar Cocok": "ISO 31000, ISO 9001, ISO 22301",
        "Kegunaan Utama": "Memetakan isu strategis internal dan eksternal yang memengaruhi pencapaian sasaran organisasi.",
    },
]
