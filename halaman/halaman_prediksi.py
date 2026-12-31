import streamlit as st

from backend.database import load_current_stock, load_sales_data
from backend.evaluasi_model import evaluasi_perbandingan_model
from backend.grafik import buat_grafik_feature_importance, buat_grafik_prediksi
from backend.model_prediksi import DAFTAR_MODEL, jalankan_prediksi_sku
from backend.tampilan import tampilkan_banner, tampilkan_kpi


def _ambil_stok_terbaru(store_id: str):
    """Mengambil stok dari session_state jika ada edit aktif, atau dari database."""
    state_key = f"stok_draft_{store_id}"
    if state_key in st.session_state and not st.session_state[state_key].empty:
        return st.session_state[state_key].copy()
    return load_current_stock(store_id)


def render_forecasting_page(user: dict):
    """Menampilkan halaman Analisis Peramalan IHSG-Style, Perbandingan Model & Explainability."""
    store_id = user["store_id"]
    store_name = user["store_name"]

    tampilkan_banner(
        badge=f"LABORATORIUM ANALITIK & ML • {store_name.upper()}",
        title="Peramalan Permintaan & Evaluasi Model",
        subtitle="Analisis tren penjualan gaya pasar, pita kepercayaan 95%, serta perbandingan akurasi 5 algoritma deret waktu.",
    )

    df_sales = load_sales_data(store_id)
    df_stock = _ambil_stok_terbaru(store_id)

    if df_sales.empty:
        st.info(
            "📭 **Belum ada data transaksi untuk dianalisis.**\n\n"
            "Silakan unggah histori penjualan terlebih dahulu di menu **📦 Input & Stok Gudang**."
        )
        return

    # Buat pemetaan SKU -> Nama Produk
    produk_df = df_sales[["sku", "nama_produk"]].drop_duplicates(subset=["sku"])
    opsi_sku = dict(zip(produk_df["sku"], produk_df["nama_produk"]))

    # Panel Kontrol Prediksi
    c1, c2, c3 = st.columns([2, 1.8, 1.2])
    with c1:
        sku_terpilih = st.selectbox(
            "Pilih Produk (SKU)",
            options=list(opsi_sku.keys()),
            format_func=lambda s: f"{s} — {opsi_sku[s]}",
        )
    with c2:
        pilihan_model = st.selectbox("Pilih Algoritma Peramalan", options=DAFTAR_MODEL, index=0)
    with c3:
        horizon_hari = st.selectbox(
            "Horizon Prediksi",
            options=[7, 14, 21, 28],
            index=1,
            format_func=lambda h: f"{h} Hari",
        )

    nama_produk = opsi_sku[sku_terpilih]

    with st.spinner(f"Menjalankan peramalan untuk {nama_produk}..."):
        hasil = jalankan_prediksi_sku(
            df_sales=df_sales,
            sku=sku_terpilih,
            horizon_hari=horizon_hari,
            pilihan_model=pilihan_model,
        )

    if not hasil["sukses"]:
        st.error(hasil["pesan"])
        return

    # Ambil info stok terkini untuk SKU terpilih
    stok_skrg = 0.0
    if not df_stock.empty and sku_terpilih in df_stock["sku"].values:
        stok_skrg = float(df_stock.loc[df_stock["sku"] == sku_terpilih, "stok_saat_ini"].iloc[0])

    # 4 Kartu Ringkasan Produk
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        tampilkan_kpi(
            label="Model Aktif Terpilih",
            value=hasil["model_dipakai"].split(" (")[0],
            subtitle=f"Pola: {hasil['info_pola']['pola'].split(' (')[0]}",
            variant="blue",
        )
    with k2:
        tampilkan_kpi(
            label=f"Total Prediksi ({horizon_hari} Hr)",
            value=f"{hasil['total_prediksi']:.1f} Unit",
            subtitle=f"Rata-rata {hasil['rata_harian']:.1f} unit/hari",
            variant="green",
        )
    with k3:
        tampilkan_kpi(
            label="Stok Fisik Saat Ini",
            value=f"{stok_skrg:.1f} Unit",
            subtitle="Sinkron dengan data gudang",
            variant="amber" if stok_skrg < hasil["total_prediksi"] else "blue",
        )
    with k4:
        selisih_stok = max(hasil["total_prediksi"] - stok_skrg, 0.0)
        tampilkan_kpi(
            label="Selisih Kebutuhan Dasar",
            value=f"{selisih_stok:.1f} Unit",
            subtitle="Belum termasuk safety stock",
            variant="red" if selisih_stok > 0 else "green",
        )

    # Grafik Utama Gaya IHSG + Garis Batas Aman Harian
    batas_aman_harian = hasil["rata_harian"] * float(user.get("safety_factor", 1.5))
    fig_ihsg = buat_grafik_prediksi(
        df_histori=hasil["histori"],
        df_forecast=hasil["forecast"],
        nama_produk=nama_produk,
        model_dipakai=hasil["model_dipakai"],
        safety_stock_harian=batas_aman_harian,
    )
    st.plotly_chart(fig_ihsg, use_container_width=True)

    with st.expander("📅 Lihat Rincian Angka Prediksi Harian & Batas Kepercayaan 95%"):
        df_fc_tampil = hasil["forecast"].copy()
        df_fc_tampil["tanggal"] = df_fc_tampil["tanggal"].dt.strftime("%Y-%m-%d")
        df_fc_tampil.columns = ["Tanggal", "Prediksi (Unit)", "Batas Bawah (95%)", "Batas Atas (95%)"]
        st.dataframe(df_fc_tampil, use_container_width=True, hide_index=True)

    st.markdown("---")

    # Bagian Evaluasi Perbandingan 5 Model & Feature Importance (Explainability)
    st.subheader("🧪 Uji Akurasi Berbasis Waktu (Time-Based Split 80% Train : 20% Test)")
    st.caption(
        "Data diuji secara berurutan tanpa pengacakan untuk membandingkan Baseline (Moving Average, Seasonal Naive), "
        "SARIMA, XGBoost, dan Croston menggunakan metrik WAPE, MAPE, dan RMSE."
    )

    df_eval, feature_imp = evaluasi_perbandingan_model(df_sales, sku_terpilih)
    if df_eval.empty:
        st.warning("Data histori produk ini kurang dari 14 hari sehingga belum bisa dilakukan evaluasi train-test split.")
    else:
        col_eval, col_imp = st.columns([1.3, 1.2])
        with col_eval:
            st.markdown("**Tabel Peringkat Akurasi Model**")
            st.dataframe(df_eval, use_container_width=True, hide_index=True)
            pemenang = df_eval.iloc[0]
            st.success(
                f"🏆 Model paling akurat untuk produk ini adalah **{pemenang['Model']}** "
                f"dengan tingkat kesalahan **WAPE {pemenang['WAPE (%)']}%**."
            )
        with col_imp:
            if feature_imp:
                fig_imp = buat_grafik_feature_importance(feature_imp)
                st.plotly_chart(fig_imp, use_container_width=True)
            else:
                st.info("Grafik kontribusi fitur akan muncul saat data mencukupi untuk pelatihan XGBoost (≥ 25 hari).")
