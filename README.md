# StokPintar — Sistem Peramal Penjualan & Rekomendasi Restock UMKM (Produk A)

Aplikasi berbasis web menggunakan **Streamlit** untuk membantu pelaku UMKM memprediksi permintaan penjualan harian/mingguan dan menghitung rekomendasi jumlah *restock* secara otomatis.

## Fitur Utama
* **Unggah & Validasi Data**: Mendukung format CSV dan Excel dengan pemeriksaan kolom otomatis.
* **Peramalan Permintaan (Forecasting)**: Membandingkan model *Baseline* (Moving Average) dengan algoritma *Machine Learning* (Ridge, Random Forest, Gradient Boosting).
* **Rekomendasi Restock**: Menghitung kebutuhan belanja stok berdasarkan prediksi permintaan, *safety stock*, dan sisa stok gudang.
* **Manajemen Akses & Keamanan**: Sistem login berbasis peran (Admin/Staf) sesuai prinsip perlindungan data.

## Struktur Repositori
* `main.py` — Aplikasi utama antarmuka pengguna (Streamlit).
* `backend/` — Logika inti pemrosesan data, model prediksi, dan evaluasi.
* `halaman/` — Modul tampilan halaman dashboard dan peramalan.
* `api/` — Layanan REST API pendukung (FastAPI).
* `riset_ml/` — Skrip eksperimen perbandingan model dan *experiment log*.
* `data/` — Dataset latih (*train set*) dan skrip pemisahan data berbasis waktu.
* `pengujian/` — Skrip pengujian otomatis (*unit test*) dan daftar *test case*.
* `dokumen/` — Dokumen SRS, Model Card, User Manual, dan Berita Acara UAT.

## Struktur Direktori
```text
├── api/
│   └── api_server.py       # Endpoint REST API (FastAPI)
├── assets/
│   ├── style.css           # Tema antarmuka utama
│   └── components/         # Komponen HTML (banner, kpi_card, profil_toko)
├── backend/
│   ├── ai_ollama.py        # Konektor & isolasi konteks LLM lokal
│   ├── database.py         # Manajemen SQLite multi-tenant & autentikasi
│   ├── evaluasi_model.py   # Backtesting kronologis & simulasi dampak bisnis
│   ├── grafik.py           # Visualisasi tren IHSG-style & feature importance (Plotly)
│   ├── model_prediksi.py   # Mesin peramalan & kalkulasi restock
│   ├── olah_data.py        # Validasi skema CSV/Excel & ekspor laporan
│   └── tampilan.py         # Renderer komponen CSS/HTML Streamlit
├── halaman/                # Modul antarmuka pengguna (Login, Beranda, Stok, Prediksi, Order, AI, Tim)
├── main.py                 # Entry point aplikasi Streamlit
└── requirements.txt        # Daftar dependensi Python

## Cara Menjalankan Aplikasi (Lokal)
1. **Clone repositori ini:**
   ```bash
   git clone https://github.com
   cd NAMA_REPO_ANDA
```

2. **Buat dan aktifkan virtual environment:**
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Mac/Linux:
   source venv/bin/activate
   ```

3. **Instal seluruh library yang dibutuhkan:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Jalankan aplikasi Streamlit:**
   ```bash
   streamlit run main.py
   ```

## Cara Menjalankan dengan Docker
1. **Build Docker image:**
   ```bash
   docker build -t stokpintar-app .
   ```
2. **Jalankan container:**
   ```bash
   docker run -p 8501:8501 stokpintar-app
   ```
   Buka browser dan akses `http://localhost:8501`.

## Akun Demo Pengujian
* **Admin**: `admin` / `admin123` *(sesuaikan dengan akun di database Anda)*

## Pembagian Tim Proyek
1. **Tim Data**: Zidane, Desi
2. **Tim Model**: Kirman, Naila
3. **Tim Pengembang Aplikasi & Ops**: Hadzami, Reva
4. **Tim Penguji (QA Independen)**: Qissy, Eka
5. **Tim Analis Bisnis & Dokumentasi**: Mutiara, Azizah
