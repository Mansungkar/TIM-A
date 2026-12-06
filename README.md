# StokPintar UMKM

Aplikasi SaaS berbasis Python untuk manajemen inventaris multi-toko, peramalan permintaan deret waktu (*time-series forecasting*), rekomendasi *restock* otomatis, serta asisten konsultasi rantai pasok berbasis AI lokal (**Ollama**).

## Fitur Utama
- **Multi-Tenant & Role-Based Access Control (RBAC):** Isolasi database per toko (`store_id`) dengan peran **Owner**, **Admin Gudang**, dan **Kasir** menggunakan Kode Undangan.
- **Peramalan Permintaan & Evaluasi Model:** Mendukung pemilihan otomatis dan perbandingan 5 algoritma (*Moving Average*, *Seasonal Naive*, *SARIMA*, *XGBoost*, dan *Croston*) berbasis *time-based split* (WAPE, MAPE, RMSE) serta *Feature Importance*.
- **Rekomendasi Restock & Order WhatsApp:** Perhitungan *Safety Stock* dinamis berdasarkan *Lead Time* supplier dan pembuatan draf pesanan WhatsApp otomatis.
- **Asisten AI Lokal (Ollama):** Integrasi penuh dengan model lokal **Qwen** (`qwen2.5:0.5b`) untuk audit angka stok dan **Llama** (`llama3.1:8b`) untuk strategi bisnis tanpa mengirim data toko ke cloud eksternal.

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