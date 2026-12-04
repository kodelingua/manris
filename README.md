# Profil dan Sistem Manajemen Risiko Terintegrasi Berbasis ISO 31000:2018

## Kata Pengantar

Pengelolaan risiko yang terstruktur dan berbasis data merupakan fondasi krusial dalam menjaga keberlanjutan kinerja, ketahanan operasional, serta pencapaian sasaran strategis organisasi. **Sistem Manajemen Risiko Terintegrasi Berbasis ISO 31000:2018** ini dikembangkan guna menyediakan sarana pencatatan, penilaian, pemantauan, dan pelaporan risiko secara berkala yang diselaraskan lintas standar *Integrated Management System* (IMS).

Ragam bahasa, diksi, dan tata penyajian publikasi serta pelaporan pada sistem ini disusun mengikuti kaidah penulisan resmi publikasi **Badan Pusat Statistik (BPS)** sebagaimana merujuk pada *Profil Statistik Kesehatan 2025* (ragam bahasa Indonesia baku EYD V, penulisan persentase menggunakan kata *persen* dengan koma desimal, penulisan nominal Rupiah rapat tanpa spasi, penomoran tabel dan gambar terstruktur, serta ulasan naratif berbasis bukti empiris).

## Cakupan Standar ISO Terintegrasi

Sistem ini mengintegrasikan kerangka kerja dan proses dari lima standar internasional utama:

1. **ISO 31000:2018** — Manajemen Risiko (Prinsip, Kerangka Kerja, dan Proses Manajemen Risiko).
2. **ISO 9001:2015** — Sistem Manajemen Mutu (*Risk-Based Thinking* Klausul 6.1).
3. **ISO/IEC 27001:2022** — Sistem Manajemen Keamanan Informasi (Klausul 6.1.2, 6.1.3, dan Annex A).
4. **ISO 45001:2018** — Sistem Manajemen Keselamatan dan Kesehatan Kerja (Identifikasi Bahaya, Penilaian Risiko K3, dan Kesiapsiagaan Darurat).
5. **ISO 22301:2019** — Sistem Manajemen Kelangsungan Bisnis (*Business Impact Analysis*, RTO/RPO, dan BCP/DRP).

## Sistematika Modul Aplikasi

1. **Dashboard Eksekutif**: Menyajikan ringkasan indikator utama, Ringkasan Eksekutif naratif dinamis, Peta Profil Risiko 5×5 (*Inheren*, *Residual*, dan *Target*), perbandingan penurunan skor terhadap batas selera risiko (*Risk Appetite*), serta sebaran risiko lintas standar ISO.
2. **Konteks dan Kerangka Kerja (Klausul 5, 6.2, dan 6.3)**: Pengelolaan profil entitas, pernyataan kebijakan manajemen risiko, penetapan batas *Risk Appetite* dan *Risk Tolerance*, analisis konteks SWOT/PESTLE, daftar pemangku kepentingan, serta skala kriteria 5×5 multi-dimensi.
3. **Register dan Penilaian Risiko (Klausul 6.4)**: Pengelolaan penuh register risiko terintegrasi lengkap dengan evaluasi efektivitas kontrol, perhitungan skor *Inheren–Residual–Target*, serta pemetaan klausul lintas ISO.
4. **Analisis ISO/IEC 31010 (Bow-Tie dan FMEA)**: Visualisasi diagram *Bow-Tie* menurut jalur penyebab, kontrol preventif, peristiwa puncak, kontrol mitigatif, dan konsekuensi; kalkulator serta diagram Pareto FMEA (*Risk Priority Number*); serta katalog teknik penilaian ISO/IEC 31010:2019.
5. **Perlakuan Risiko dan Mitigasi (Klausul 6.5)**: Pemantauan rencana aksi perlakuan risiko, alokasi anggaran, analisis biaya-manfaat (*Return on Security/Risk Investment*), serta pemutakhiran progres implementasi.
6. **Pemantauan KRI dan Insiden (Klausul 6.6)**: Pemantauan *Key Risk Indicators* (KRI) berdasarkan ambang batas zona Hijau, Kuning, dan Merah beserta arah tren, serta basis data kejadian insiden (*Loss Event Database*) dan pembelajaran (*Lessons Learned*).
7. **Integrasi Lintas ISO dan Maturitas (Klausul 4 dan 5)**: Pemetaan cakupan risiko menurut standar ISO, matriks keselarasan *Harmonized Structure* (HLS), serta evaluasi tingkat kematangan (maturitas) pada 8 prinsip dan 6 komponen kerangka kerja ISO 31000:2018.
8. **Pelaporan, Ekspor, dan Jejak Audit (Klausul 6.7)**: Ekspor *Workbook* Excel terformat (7 lembar kerja), Laporan Profil Risiko Dewan Komisaris dan Direksi (*Board Risk Report* HTML siap cetak), ekspor CSV, cadangan JSON penuh, serta catatan jejak audit (*Audit Trail*) otomatis.

## Petunjuk Pengoperasian

```powershell
cd sistem-manajemen-risiko-iso
python -m streamlit run app.py
```

Aplikasi dapat diakses melalui peramban pada alamat `http://localhost:8501`. Basis data SQLite (`data/erm_iso31000.db`) terbentuk secara otomatis beserta data rujukan korporasi (**PT Nusantara Sinergi Industri Tbk**).
